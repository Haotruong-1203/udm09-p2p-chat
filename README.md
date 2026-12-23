# UDM_09 Ứng dụng chat P2P qua mạng LAN

## Giới thiệu dự án
- Tên đề tài: Ứng dụng Chat Peer-to-Peer (P2P) không dùng sever trung tâm.<br>
- Nền tảng: Desktop App(Python).<br>
- Video demo:

## Thành viên nhóm
| STT | Họ và tên | MSSV | Tài khoản GitHub | Vai trò / Công việc |
| :--- | :--- | :--- | :--- | :--- |
| 1 | La Chí Hoàng | 089206004143 | hoang113ne! |  |
| 2 | Trương Công Hào | MSSV | haotruong-1203 |  |
| 3 | Trần Văn Đức | MSSV | tranvanduc21092k6-netizen |  |
| 4 | Trần Văn Hiến | MSSV | TranVanHien2913 |  |
| 5 | Trần Quang Trí Nguyên | MSSV | tringuyen-uth |  |
| 6 | Nguyễn Lê Như Quỳnh | MSSV | nguyenlequynh17-prog |  |

## Chức năng chính
* **Giao tiếp P2P trực tiếp:** Các peer tự khám phá nhau trong LAN (UDP broadcast) và trao đổi trực tiếp qua TCP socket, không dùng server trung tâm chuyển tiếp tin nhắn.<br>
* **Toàn bộ thao tác qua GUI:** Cấu hình IP/Port/tên, xem trạng thái kết nối/đang xử lý/thành công/thất bại, không treo giao diện khi chạy tác vụ mạng.<br>
* **Tính năng tin nhắn:**
  * Gửi/nhận tin nhắn trực tiếp giữa các peer.<br>
  * **Reply** tin nhắn cụ thể và hiển thị trích dẫn nội dung được reply.<br>
  * **Forward** tin nhắn sang peer hoặc cuộc trò chuyện khác qua kết nối P2P.<br>
  * Hiển thị **avatar** trong danh sách peer và khu vực tin nhắn.<br>
  * Chọn, gửi và hiển thị **emoji** trong nội dung tin nhắn.<br>
* **Ổn định, bảo mật & ghi log:** Kiểm tra dữ liệu đầu vào, timeout socket, xử lý ngắt kết nối đột ngột, giải phóng tài nguyên, ghi log sự kiện (không ghi dữ liệu bí mật/secret/key).<br>

## Kiến trúc & giao thức mạng
* **Mô hình:** Peer-to-Peer (mỗi tiến trình vừa lắng nghe TCP vừa kết nối tới peer khác).<br>
* **Discovery:** UDP Broadcast trên cổng cấu hình (mặc định "54545") kèm "peer_id", "name", "tcp_port","avatar_hash".<br>
* **Truyền tải:** TCP socket với **Length-Prefixed Framing** (4-byte độ dài + payload JSON UTF-8).<br>
* **Loại message chính:** "HELLO", "MSG", "ACK", "AVATAR_REQ", "AVATAR_RES", "BYE", "ERROR".<br>
* **Lưu trữ cục bộ:** SQLite ("peers", "messages") và cache avatar cục bộ.<br>

## Cấu trúc dự án
```text
.
├── .gitignore
├── README.md
├── Code/
│   ├── main.py
│   ├── config.py
│   ├── protocol.py
│   ├── network/
│   ├── storage/
│   ├── utils/
│   └── ui/
├── DOCX/                  # Báo cáo đồ án
├── PPTX/                  # Slide thuyết trình
└── Extra/                 # Sơ đồ, cấu hình mẫu, log/ảnh/video kiểm thử
```

## Môi trường
- Python: 3.10+
- Thư viện: Standard library (socket, threading, json, struct, queue, sqlite3, tkinter, logging) + Pillow (nếu xử lý/resize avatar).<br>
- Mạng: Các thiết bị/tiến trình nằm trong cùng mạng LAN (hoặc chạy nhiều tiến trình riêng biệt trên cùng máy để test cục bộ).<br>

## Cấu hình
- Các tham số mạng không hard-code cố định một máy; chỉnh trong Code/config.py hoặc qua giao diện/tham số khởi chạy:<br>
  * HOST / BIND_IP (ví dụ 0.0.0.0)<br>
  * TCP_PORT (cổng lắng nghe của peer; có thể chọn tự động hoặc nhập tay)<br>
  * UDP_DISCOVERY_PORT (ví dụ 54545)<br>
  * SOCKET_TIMEOUT (giây)<br>
  * LOG_PATH / DB_PATH<br>



