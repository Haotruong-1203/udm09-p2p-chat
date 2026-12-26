from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

AVATAR_DIR = Path(__file__).resolve().parent / "avatars"

COMMON_EMOJIS = [
    "😀", "😂", "🥰", "😎", "🤔", "😭", "😡", "😴",
    "👍", "👎", "🙏", "🤝", "👏", "❤️", "🔥", "🎉",
    "✨", "💯", "👌", "🚀", "📌", "✅", "❌", "😅",
]

AVATAR_COLORS = [
    "#3B82F6", "#10B981", "#F59E0B", "#EF4444",
    "#8B5CF6", "#EC4899", "#06B6D4", "#6366F1",
]


def _format_time(timestamp) -> str:
    """Chuyển Unix timestamp thành chuỗi HH:MM, an toàn nếu dữ liệu lỗi."""
    try:
        if isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool):
            return datetime.fromtimestamp(timestamp).strftime("%H:%M")
    except (OSError, OverflowError, ValueError):
        pass
    return ""


def _make_avatar_pixmap(avatar_name: str, sender_name: str, size: int = 34) -> QPixmap:
    """Tạo ảnh avatar tròn từ Code/avatars/<avatar_name>, hoặc vòng tròn chữ cái đầu."""
    result = QPixmap(size, size)
    result.fill(Qt.transparent)

    painter = QPainter(result)
    painter.setRenderHint(QPainter.Antialiasing, True)

    clip_path = QPainterPath()
    clip_path.addEllipse(0, 0, size, size)
    painter.setClipPath(clip_path)

    loaded = False
    if avatar_name:
        img_path = AVATAR_DIR / Path(avatar_name).name
        if img_path.is_file():
            src = QPixmap(str(img_path))
            if not src.isNull():
                scaled = src.scaled(
                    size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
                )
                x = (scaled.width() - size) // 2
                y = (scaled.height() - size) // 2
                painter.drawPixmap(0, 0, scaled, x, y, size, size)
                loaded = True

    if not loaded:
        label_name = (sender_name or "?").strip()
        initial = label_name[0].upper() if label_name else "?"
        color_idx = sum(ord(ch) for ch in label_name) % len(AVATAR_COLORS)
        painter.fillRect(0, 0, size, size, QColor(AVATAR_COLORS[color_idx]))
        painter.setPen(Qt.white)
        font = painter.font()
        font.setBold(True)
        font.setPointSize(max(9, size // 3))
        painter.setFont(font)
        painter.drawText(result.rect(), Qt.AlignCenter, initial)

    painter.end()
    return result


class _MessageBubble(QWidget):
    """Một dòng tin nhắn: avatar + bong bóng trái/phải + trích dẫn reply + forward + giờ."""

    reply_clicked = Signal(dict)
    forward_clicked = Signal(dict)

    def __init__(self, msg: dict, is_me: bool, replied_msg: dict | None = None, parent=None):
        super().__init__(parent)
        self.msg = dict(msg)
        self.is_me = is_me

        outer = QHBoxLayout(self)
        outer.setContentsMargins(8, 4, 8, 4)
        outer.setSpacing(8)

        avatar_label = QLabel()
        avatar_label.setFixedSize(34, 34)
        avatar_label.setPixmap(
            _make_avatar_pixmap(
                str(msg.get("avatar") or ""),
                str(msg.get("sender_name") or ("Bạn" if is_me else "?")),
                size=34,
            )
        )

        # Khung bong bóng
        bubble = QFrame()
        bubble.setObjectName("bubble_me" if is_me else "bubble_peer")
        bubble.setMaximumWidth(420)
        bubble.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        bubble.setContextMenuPolicy(Qt.CustomContextMenu)
        bubble.customContextMenuRequested.connect(self._show_context_menu)

        if is_me:
            bubble.setStyleSheet(
                """
                QFrame#bubble_me {
                    background-color: #2563EB;
                    border-radius: 12px;
                }
                """
            )
        else:
            bubble.setStyleSheet(
                """
                QFrame#bubble_peer {
                    background-color: #F1F5F9;
                    border: 1px solid #E2E8F0;
                    border-radius: 12px;
                }
                """
            )

        bubble_layout = QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(10, 8, 10, 8)
        bubble_layout.setSpacing(4)

        text_color = "#FFFFFF" if is_me else "#0F172A"
        sub_color = "#DBEAFE" if is_me else "#64748B"

        # Tên người gửi (hiện với tin của đối phương)
        if not is_me:
            sender_lbl = QLabel(str(msg.get("sender_name") or "Peer"))
            sender_lbl.setStyleSheet(
                "color: #1E40AF; font-weight: 600; font-size: 11px; background: transparent;"
            )
            bubble_layout.addWidget(sender_lbl)

        # Nhãn chuyển tiếp nếu có forwarded_from
        forwarded_from = msg.get("forwarded_from")
        if forwarded_from:
            fwd_lbl = QLabel(f"↪ Chuyển tiếp từ {forwarded_from}")
            fwd_lbl.setStyleSheet(
                f"color: {sub_color}; font-style: italic; font-size: 11px; background: transparent;"
            )
            bubble_layout.addWidget(fwd_lbl)

        # Khung trích dẫn nếu có reply_to
        reply_to = msg.get("reply_to")
        if reply_to:
            quote_frame = QFrame()
            quote_bg = "rgba(255, 255, 255, 0.16)" if is_me else "#E2E8F0"
            quote_border = "#93C5FD" if is_me else "#3B82F6"
            quote_frame.setStyleSheet(
                f"""
                QFrame {{
                    background-color: {quote_bg};
                    border-left: 3px solid {quote_border};
                    border-radius: 4px;
                }}
                """
            )
            q_layout = QVBoxLayout(quote_frame)
            q_layout.setContentsMargins(6, 4, 6, 4)
            q_layout.setSpacing(1)

            if replied_msg:
                q_sender = str(replied_msg.get("sender_name") or "Tin nhắn")
                q_content = str(replied_msg.get("content") or "")
                if len(q_content) > 60:
                    q_content = q_content[:57] + "..."
                quote_text = f"↩ {q_sender}: {q_content}"
            else:
                quote_text = f"↩ Trả lời tin nhắn ({str(reply_to)[:8]})"

            q_lbl = QLabel(quote_text)
            q_lbl.setWordWrap(True)
            q_lbl.setStyleSheet(
                f"color: {sub_color}; font-size: 11px; background: transparent;"
            )
            q_layout.addWidget(q_lbl)
            bubble_layout.addWidget(quote_frame)

        # Nội dung chính
        content_lbl = QLabel(str(msg.get("content") or ""))
        content_lbl.setWordWrap(True)
        content_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        content_lbl.setStyleSheet(
            f"color: {text_color}; font-size: 13px; background: transparent;"
        )
        bubble_layout.addWidget(content_lbl)

        # Giờ gửi
        time_str = _format_time(msg.get("timestamp"))
        if time_str:
            time_lbl = QLabel(time_str)
            time_lbl.setAlignment(Qt.AlignRight)
            time_lbl.setStyleSheet(
                f"color: {sub_color}; font-size: 10px; background: transparent;"
            )
            bubble_layout.addWidget(time_lbl)

        # Căn trái (peer) hoặc căn phải (mình)
        if is_me:
            outer.addStretch(1)
            outer.addWidget(bubble, 0, Qt.AlignBottom)
            outer.addWidget(avatar_label, 0, Qt.AlignBottom)
        else:
            outer.addWidget(avatar_label, 0, Qt.AlignBottom)
            outer.addWidget(bubble, 0, Qt.AlignBottom)
            outer.addStretch(1)

    def _show_context_menu(self, pos):
        menu = QMenu(self)
        reply_action = menu.addAction("↩ Trả lời (Reply)")
        forward_action = menu.addAction("↪ Chuyển tiếp (Forward)")
        chosen = menu.exec(self.sender().mapToGlobal(pos))
        if chosen == reply_action:
            self.reply_clicked.emit(self.msg)
        elif chosen == forward_action:
            self.forward_clicked.emit(self.msg)


class ChatView(QWidget):
    """Khung chat bên phải: danh sách bong bóng tin nhắn, emoji, reply và forward."""

    send_requested = Signal(str, object)
    forward_requested = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._messages_by_id: dict[str, dict] = {}
        self._reply_to_id: str | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        # Thanh tiêu đề cuộc trò chuyện (tùy chọn cho gui.py cập nhật)
        self.header_frame = QFrame()
        self.header_frame.setStyleSheet(
            "QFrame { background-color: #F8FAFC; border-bottom: 1px solid #E2E8F0; }"
        )
        header_layout = QHBoxLayout(self.header_frame)
        header_layout.setContentsMargins(10, 6, 10, 6)
        self.header_label = QLabel("Khung chat")
        self.header_label.setStyleSheet("font-weight: 600; font-size: 13px; color: #0F172A;")
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("font-size: 11px; color: #64748B;")
        header_layout.addWidget(self.header_label)
        header_layout.addStretch(1)
        header_layout.addWidget(self.status_label)
        root.addWidget(self.header_frame)

        # Vùng cuộn chứa các bong bóng tin nhắn
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setStyleSheet("QScrollArea { background-color: #FFFFFF; }")

        self._messages_container = QWidget()
        self._messages_container.setStyleSheet("background-color: #FFFFFF;")
        self._messages_layout = QVBoxLayout(self._messages_container)
        self._messages_layout.setContentsMargins(4, 8, 4, 8)
        self._messages_layout.setSpacing(2)
        self._messages_layout.addStretch(1)

        self.scroll_area.setWidget(self._messages_container)
        root.addWidget(self.scroll_area, 1)

        # Thanh xem trước khi đang Reply (mặc định ẩn)
        self.reply_bar = QFrame()
        self.reply_bar.setVisible(False)
        self.reply_bar.setStyleSheet(
            """
            QFrame {
                background-color: #EFF6FF;
                border-left: 3px solid #2563EB;
                border-radius: 6px;
            }
            """
        )
        reply_bar_layout = QHBoxLayout(self.reply_bar)
        reply_bar_layout.setContentsMargins(8, 4, 6, 4)
        self.reply_label = QLabel("")
        self.reply_label.setStyleSheet("color: #1E3A8A; font-size: 12px;")
        cancel_reply_btn = QPushButton("✕")
        cancel_reply_btn.setFixedSize(22, 22)
        cancel_reply_btn.setToolTip("Hủy trả lời")
        cancel_reply_btn.setStyleSheet(
            "QPushButton { border: none; color: #64748B; font-weight: bold; }"
            "QPushButton:hover { color: #0F172A; }"
        )
        cancel_reply_btn.clicked.connect(self.clear_reply)
        reply_bar_layout.addWidget(self.reply_label, 1)
        reply_bar_layout.addWidget(cancel_reply_btn)
        root.addWidget(self.reply_bar)

        # Hàng nhập liệu: nút Emoji + ô nhập + nút Gửi
        input_row = QHBoxLayout()
        input_row.setContentsMargins(4, 0, 4, 4)
        input_row.setSpacing(6)

        self.emoji_button = QPushButton("😀")
        self.emoji_button.setFixedSize(36, 34)
        self.emoji_button.setToolTip("Chọn emoji")
        self.emoji_button.clicked.connect(self._open_emoji_picker)

        self.input = QLineEdit()
        self.input.setPlaceholderText("Nhập tin nhắn... (chuột phải vào tin để Reply/Forward)")
        self.input.setMinimumHeight(34)
        self.input.returnPressed.connect(self._send)

        self.send_button = QPushButton("Gửi")
        self.send_button.setMinimumHeight(34)
        self.send_button.setMinimumWidth(68)
        self.send_button.setStyleSheet(
            """
            QPushButton {
                background-color: #2563EB;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #1D4ED8; }
            """
        )
        self.send_button.clicked.connect(self._send)

        input_row.addWidget(self.emoji_button)
        input_row.addWidget(self.input, 1)
        input_row.addWidget(self.send_button)
        root.addLayout(input_row)

        self._emoji_menu = self._build_emoji_menu()

    def set_peer_header(self, name: str, status: str = ""):
        """Tùy chọn cho gui.py gọi khi người dùng bấm chọn một peer."""
        self.header_label.setText(name or "Khung chat")
        self.status_label.setText(status)

    def add_message(self, msg: dict, is_me: bool):
        """Thêm một bong bóng tin nhắn vào khung chat."""
        msg_id = msg.get("message_id")
        if msg_id:
            self._messages_by_id[str(msg_id)] = dict(msg)

        reply_to = msg.get("reply_to")
        replied_msg = self._messages_by_id.get(str(reply_to)) if reply_to else None

        bubble = _MessageBubble(msg, is_me=is_me, replied_msg=replied_msg)
        bubble.reply_clicked.connect(self._start_reply)
        bubble.forward_clicked.connect(self._emit_forward)

        # Chèn trước stretch cuối cùng để tin nhắn xếp từ trên xuống
        insert_pos = max(0, self._messages_layout.count() - 1)
        self._messages_layout.insertWidget(insert_pos, bubble)
        self._scroll_to_bottom()

    def load_history(self, messages: list, my_id: str | None = None):
        """Xóa khung chat cũ và nạp lại danh sách lịch sử tin nhắn (cũ trước, mới sau)."""
        self.clear_messages()
        for msg in messages:
            if not isinstance(msg, dict):
                continue
            if my_id is not None:
                is_me = msg.get("sender_id") == my_id
            else:
                is_me = bool(msg.get("is_me", False))
            self.add_message(msg, is_me)

    def clear_messages(self):
        """Xóa toàn bộ tin nhắn đang hiển thị và hủy trạng thái reply."""
        self._messages_by_id.clear()
        self.clear_reply()
        # Giữ lại item stretch cuối cùng
        while self._messages_layout.count() > 1:
            item = self._messages_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def clear_reply(self):
        """Hủy trạng thái đang trả lời tin nhắn."""
        self._reply_to_id = None
        self.reply_label.setText("")
        self.reply_bar.setVisible(False)

    def _start_reply(self, msg: dict):
        msg_id = msg.get("message_id")
        if not msg_id:
            return
        self._reply_to_id = str(msg_id)
        sender = str(msg.get("sender_name") or "Tin nhắn")
        content = str(msg.get("content") or "")
        if len(content) > 55:
            content = content[:52] + "..."
        self.reply_label.setText(f"Đang trả lời {sender}: {content}")
        self.reply_bar.setVisible(True)
        self.input.setFocus()

    def _emit_forward(self, msg: dict):
        self.forward_requested.emit(dict(msg))

    def _build_emoji_menu(self) -> QMenu:
        menu = QMenu(self)
        panel = QWidget(menu)
        grid = QGridLayout(panel)
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setSpacing(4)

        cols = 6
        for idx, emoji in enumerate(COMMON_EMOJIS):
            btn = QPushButton(emoji)
            btn.setFixedSize(32, 32)
            btn.setStyleSheet(
                "QPushButton { border: none; font-size: 16px; border-radius: 4px; }"
                "QPushButton:hover { background-color: #E2E8F0; }"
            )
            btn.clicked.connect(lambda _checked=False, e=emoji: self._insert_emoji(e))
            grid.addWidget(btn, idx // cols, idx % cols)

        action = QWidgetAction(menu)
        action.setDefaultWidget(panel)
        menu.addAction(action)
        return menu

    def _open_emoji_picker(self):
        pos = self.emoji_button.mapToGlobal(self.emoji_button.rect().topLeft())
        self._emoji_menu.exec(pos)

    def _insert_emoji(self, emoji: str):
        self.input.insert(emoji)
        self._emoji_menu.close()
        self.input.setFocus()

    def _send(self):
        text = self.input.text().strip()
        if not text:
            return
        reply_to = self._reply_to_id
        self.input.clear()
        self.clear_reply()
        self.send_requested.emit(text, reply_to)

    def _scroll_to_bottom(self):
        def _do_scroll():
            bar = self.scroll_area.verticalScrollBar()
            bar.setValue(bar.maximum())

        QTimer.singleShot(0, _do_scroll)


# --- Chạy kiểm tra độc lập: py Code/chat_view.py ---
if __name__ == "__main__":
    import sys
    import time
    import uuid
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    me_id = str(uuid.uuid4())
    peer_id = str(uuid.uuid4())

    view = ChatView()
    view.setWindowTitle("Demo ChatView - UDM_09 (Hào)")
    view.resize(520, 600)
    view.set_peer_header("Nguyễn Văn A", "Online")

    now = time.time()
    m1_id = str(uuid.uuid4())
    sample_history = [
        {
            "type": "chat",
            "message_id": m1_id,
            "sender_id": peer_id,
            "sender_name": "Nguyễn Văn A",
            "avatar": "2.png",
            "content": "Chào Hào, test khung chat bong bóng bên trái nhé!",
            "reply_to": None,
            "forwarded_from": None,
            "timestamp": now - 120,
        },
        {
            "type": "chat",
            "message_id": str(uuid.uuid4()),
            "sender_id": me_id,
            "sender_name": "Hào",
            "avatar": "1.png",
            "content": "Ok luôn, đây là tin nhắn bên phải + reply thử nè 😀",
            "reply_to": m1_id,
            "forwarded_from": None,
            "timestamp": now - 60,
        },
        {
            "type": "chat",
            "message_id": str(uuid.uuid4()),
            "sender_id": peer_id,
            "sender_name": "Nguyễn Văn A",
            "avatar": "2.png",
            "content": "Tin này được chuyển tiếp từ nhóm khác.",
            "reply_to": None,
            "forwarded_from": "Trí Nguyên",
            "timestamp": now - 20,
        },
    ]
    view.load_history(sample_history, me_id)

    def _on_send(content, reply_to):
        new_msg = {
            "type": "chat",
            "message_id": str(uuid.uuid4()),
            "sender_id": me_id,
            "sender_name": "Hào",
            "avatar": "1.png",
            "content": content,
            "reply_to": reply_to,
            "forwarded_from": None,
            "timestamp": time.time(),
        }
        view.add_message(new_msg, True)

    def _on_forward(msg):
        fwd_msg = {
            "type": "chat",
            "message_id": str(uuid.uuid4()),
            "sender_id": me_id,
            "sender_name": "Hào",
            "avatar": "1.png",
            "content": msg["content"],
            "reply_to": None,
            "forwarded_from": msg["sender_name"],
            "timestamp": time.time(),
        }
        view.add_message(fwd_msg, True)

    view.send_requested.connect(_on_send)
    view.forward_requested.connect(_on_forward)
    view.show()
    sys.exit(app.exec())
