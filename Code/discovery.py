import socket
import threading
import time
import uuid

import protocol

DISCOVERY_PORT = 50000              # Cổng UDP dùng chung để các máy tìm nhau trong LAN
BROADCAST_ADDR = "255.255.255.255"  # Địa chỉ broadcast gửi tới mọi máy cùng mạng LAN
HEARTBEAT_INTERVAL = 2.0            # Cứ 2 giây gửi gói hello 1 lần
PEER_TIMEOUT = 6.0                  # Quá 6 giây (lỡ 3 nhịp hello) không thấy thì báo mất
CLEANUP_INTERVAL = 1.0              # Cứ 1 giây quét kiểm tra timeout 1 lần
BUFFER_SIZE = 4096                  # Số byte tối đa đọc mỗi lần từ socket UDP


class Discovery:
    def __init__(self, me, on_peer_found, on_peer_lost):
        self.me = me
        self.on_peer_found = on_peer_found
        self.on_peer_lost = on_peer_lost

        # Danh sách peer online: {sender_id: {"peer": dict, "last_seen": float}}
        self.peers = {}
        # Lock bảo vệ self.peers khi luồng nhận gói và luồng quét timeout cùng truy cập
        self.lock = threading.Lock()

        self.sock = None
        self._stop_event = threading.Event()
        self._threads = []

    def start(self):
        """Mở socket UDP và chạy 3 luồng nền: phát hello, nghe gói, kiểm tra timeout."""
        if self.sock is not None:
            return

        self._stop_event.clear()

        # AF_INET = IPv4, SOCK_DGRAM = UDP
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # Cho phép dùng lại cổng ngay nếu vừa tắt app và mở lại
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # Bắt buộc bật quyền broadcast để hệ điều hành cho gửi tới 255.255.255.255
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            # Đặt timeout 1 giây để recvfrom() không bị kẹt vĩnh viễn khi thoát app
            sock.settimeout(1.0)
            # Lắng nghe trên mọi card mạng tại cổng DISCOVERY_PORT
            sock.bind(("", DISCOVERY_PORT))
        except OSError:
            sock.close()
            raise

        self.sock = sock

        # daemon=True để các luồng nền tự dừng theo khi chương trình chính thoát đột ngột
        self._threads = [
            threading.Thread(target=self._broadcast_loop, daemon=True),
            threading.Thread(target=self._listen_loop, daemon=True),
            threading.Thread(target=self._cleanup_loop, daemon=True),
        ]
        for t in self._threads:
            t.start()

    def stop(self):
        """Dừng 3 luồng nền, đóng socket và dọn danh sách peer."""
        if self.sock is None:
            return

        self._stop_event.set()
        for t in self._threads:
            t.join(timeout=2.0)

        try:
            self.sock.close()
        except OSError:
            pass
        finally:
            self.sock = None
            self._threads = []
            with self.lock:
                self.peers.clear()

    def get_peers(self):
        """Trả về bản sao danh sách các peer đang online (an toàn cho đa luồng)."""
        with self.lock:
            return [entry["peer"].copy() for entry in self.peers.values()]

    def _broadcast_loop(self):
        """Luồng 1: Cứ 2 giây phát gói hello báo máy mình còn online."""
        while not self._stop_event.is_set():
            msg = protocol.make_hello(self.me)
            data = protocol.encode(msg)
            try:
                self.sock.sendto(data, (BROADCAST_ADDR, DISCOVERY_PORT))
            except OSError as err:
                # Tạm mất Wi-Fi thì chỉ in cảnh báo, tránh làm crash app
                print(f"[Discovery] Lỗi gửi UDP: {err}")

            # Dùng Event.wait() thay time.sleep() để khi gọi stop() luồng thoát ngay
            self._stop_event.wait(HEARTBEAT_INTERVAL)

    def _listen_loop(self):
        """Luồng 2: Liên tục nhận gói UDP broadcast từ các máy khác trong LAN."""
        while not self._stop_event.is_set():
            try:
                data, addr = self.sock.recvfrom(BUFFER_SIZE)
            except socket.timeout:
                continue  # Hết 1 giây chưa có gói mới -> quay lại kiểm tra cờ dừng
            except OSError:
                if self._stop_event.is_set():
                    break
                continue

            self._handle_packet(data, addr)

    def _handle_packet(self, data, addr):
        """Giải mã bằng protocol.decode() và cập nhật danh sách peer."""
        msg = protocol.decode(data)
        if msg is None or msg["type"] != "hello":
            return

        sender_id = msg["sender_id"]
        # Lọc gói broadcast dội ngược từ chính máy mình
        if sender_id == self.me["sender_id"]:
            return

        tcp_port = msg["tcp_port"]
        # Trong Python bool là lớp con của int nên chặn luôn giá trị True/False
        if isinstance(tcp_port, bool) or not (1 <= tcp_port <= 65535):
            return

        # Lấy IP thật từ header gói UDP (addr[0]), không phải tự gửi IP trong JSON
        peer = {
            "sender_id": sender_id,
            "sender_name": msg["sender_name"],
            "avatar": msg["avatar"],
            "ip": addr[0],
            "tcp_port": tcp_port,
        }

        is_new = False
        with self.lock:
            if sender_id not in self.peers:
                is_new = True
            self.peers[sender_id] = {
                "peer": peer,
                "last_seen": time.time(),
            }

        # Gọi callback BÊN NGOÀI lock để tránh deadlock nếu callback gọi ngược get_peers()
        if is_new and self.on_peer_found:
            self.on_peer_found(peer.copy())

    def _cleanup_loop(self):
        """Luồng 3: Quét xóa máy im lặng quá PEER_TIMEOUT (tắt app, rớt mạng)."""
        while not self._stop_event.is_set():
            now = time.time()
            lost_peers = []

            with self.lock:
                expired_ids = [
                    sender_id
                    for sender_id, entry in self.peers.items()
                    if now - entry["last_seen"] > PEER_TIMEOUT
                ]
                for sender_id in expired_ids:
                    lost_peers.append(self.peers.pop(sender_id)["peer"])

            if self.on_peer_lost:
                for peer in lost_peers:
                    self.on_peer_lost(peer.copy())

            self._stop_event.wait(CLEANUP_INTERVAL)


# --- Chạy kiểm tra độc lập: python Code/discovery.py ---
if __name__ == "__main__":
    def show_found(peer):
        print(f"[+ ONLINE]  {peer['sender_name']} ({peer['ip']}:{peer['tcp_port']}) - ID: {peer['sender_id'][:8]}")

    def show_lost(peer):
        print(f"[- OFFLINE] {peer['sender_name']} ({peer['ip']}:{peer['tcp_port']}) - ID: {peer['sender_id'][:8]}")

    name = input("Nhập tên máy này: ").strip() or socket.gethostname()
    me = {
        "sender_id": str(uuid.uuid4()),
        "sender_name": name,
        "avatar": "1.png",
        "tcp_port": 5000,
    }

    discovery = Discovery(me, show_found, show_lost)
    try:
        discovery.start()
        print(f"Đang tìm peer qua UDP Broadcast (cổng {DISCOVERY_PORT})...")
        print(f"ID máy này: {me['sender_id'][:8]} | Nhấn Ctrl+C để thoát.\n")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nĐang dừng...")
    finally:
        discovery.stop()
        print("Đã dừng.")