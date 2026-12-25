class Network:
    def __init__(self, on_message, on_disconnect):
        self.on_message = on_message
        self.on_disconnect = on_disconnect

    def start(self, port):
        pass

    def connect(self, ip, port):
        return None

    def send(self, peer_id, msg) -> bool:
        return False


import logging
import socket
import threading

import protocol


# lớp quản lý kết nối TCP giữa các máy trong mạng LAN.
class Network:
    # khởi tạo: lưu hàm callback và danh sách máy đang kết nối.
    def __init__(self, on_message, on_disconnect):
        self.me = None
        self.on_message = on_message
        self.on_disconnect = on_disconnect
        self.port = 5000
        self.peers = {}
        self.lock = threading.Lock()

    # mở cổng chờ máy khác kết nối (chạy nền, không treo).
    def start(self, port):
        try:
            server = socket.create_server(("", port))
        except OSError:
            logging.exception("Không mở được cổng %s", port)
            return
        self.port = server.getsockname()[1]
        threading.Thread(target=self._accept, args=(server,), daemon=True).start()

    # chủ động kết nối tới máy khác, trả về peer_id hoặc None.
    def connect(self, ip, port):
        try:
            sock = socket.create_connection((ip, port), timeout=5)
        except OSError as error:
            logging.warning("Không kết nối được %s: %s", ip, error)
            return None
        hello = self._handshake(sock)
        if hello is None:
            return None
        threading.Thread(target=self._read, args=(sock, hello), daemon=True).start()
        return hello["sender_id"]

    # gửi một gói tin tới máy có peer_id.
    def send(self, peer_id, msg) -> bool:
        sock = self.peers.get(peer_id)
        if sock is None:
            return False
        try:
            with self.lock:
                sock.sendall(protocol.encode(msg))
            return True
        except (OSError, TypeError, ValueError) as error:
            logging.warning("Gửi lỗi: %s", error)
            return False

    # luồng nền: nhận kết nối mới.
    def _accept(self, server):
        while True:
            sock, _ = server.accept()
            threading.Thread(target=self._serve, args=(sock,), daemon=True).start()

    # xử lý một máy vừa kết nối vào.
    def _serve(self, sock):
        hello = self._handshake(sock)
        if hello:
            self._read(sock, hello)

    # bắt tay: hai bên gửi hello cho nhau.
    def _handshake(self, sock):
        try:
            sock.settimeout(5)
            sock.sendall(protocol.encode(protocol.make_hello(self.me, self.port)))
            hello = protocol.decode(sock)
            if not hello or hello["type"] != "hello":
                raise ValueError("không nhận được hello")
            sock.settimeout(None)
        except Exception as error:
            logging.warning("Bắt tay thất bại: %s", error)
            sock.close()
            return None
        self.peers[hello["sender_id"]] = sock
        return hello

    # đọc gói tin liên tục và báo khi mất kết nối.
    def _read(self, sock, hello):
        peer_id = hello["sender_id"]
        msg = hello
        try:
            while msg:
                self.on_message(peer_id, msg)
                msg = protocol.decode(sock)
        except Exception:
            logging.exception("Lỗi kết nối với %s", peer_id)
        sock.close()
        if self.peers.get(peer_id) is sock:
            del self.peers[peer_id]
            self.on_disconnect(peer_id)
