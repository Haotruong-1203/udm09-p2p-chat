from pathlib import Path
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMenu, QPushButton, QSplitter, QVBoxLayout, QWidget, QFrame, QScrollArea, QWidgetAction,
)
from chat_view import ChatView

EMOJI_GROUPS = {
    "Mặt cười": ["😀", "😃", "😄", "😁", "😅", "😂", "🤣", "😊", "🥰", "😎", "🤩", "🤔", "😴", "😭", "😡"],
    "Cử chỉ": ["👍", "👎", "👌", "✌️", "🤞", "🤟", "👏", "🙌", "🤝", "🙏", "💪", "🫡"],
    "Cảm xúc & biểu tượng": ["❤️", "🧡", "💛", "💚", "💙", "💜", "🔥", "✨", "🎉", "💯", "🚀", "📌", "✅", "❌"],
}


class MainWindow(QMainWindow):
    peer_selected = Signal(str)
    connect_requested = Signal(str, int)
    send_message_requested = Signal(str, str, object)  # peer_id, content, reply_to
    forward_message_requested = Signal(str, dict)      # target_peer_id, msg

    def __init__(self, me=None, avatar_dir="data/avatars"):
        super().__init__()
        self.me = me or {"sender_id": "", "sender_name": "Tôi", "avatar": "1.png", "tcp_port": 5000}
        self.avatar_dir = Path(avatar_dir)
        self._peers, self._active_id = {}, None
        self._reply_to, self._forward_msg = None, None
        self.setWindowTitle(f"P2P Chat - {self.me.get('sender_name', 'Tôi')}")
        self.resize(860, 540)
        self._build_ui()

    def _icon(self, name, size=24):
        p = self.avatar_dir / name if name else None
        return QIcon(QPixmap(str(p)).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)) if p and p.is_file() else QIcon()

    def _build_ui(self):
        # Cột trái: kết nối thủ công + danh sách peer
        left = QWidget()
        l_lay = QVBoxLayout(left)
        conn = QHBoxLayout()
        self.ip_in = QLineEdit(placeholderText="IP peer")
        self.port_in = QLineEdit("5000", placeholderText="Port")
        self.port_in.setFixedWidth(56)
        btn_conn = QPushButton("Kết nối")
        btn_conn.clicked.connect(self._on_connect)
        conn.addWidget(self.ip_in); conn.addWidget(self.port_in); conn.addWidget(btn_conn)
        l_lay.addLayout(conn)

        self.peer_list = QListWidget()
        self.peer_list.currentItemChanged.connect(self._on_peer_changed)
        l_lay.addWidget(self.peer_list)

        # Cột phải: header + banner reply/forward + ChatView + emoji
        right = QWidget()
        r_lay = QVBoxLayout(right)
        self.header = QLabel("Chọn peer để chat")
        r_lay.addWidget(self.header)

        self.ctx_bar = QWidget()
        ctx_lay = QHBoxLayout(self.ctx_bar)
        self.ctx_lbl = QLabel()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.clear_context)
        ctx_lay.addWidget(self.ctx_lbl); ctx_lay.addWidget(btn_cancel)
        self.ctx_bar.hide()
        r_lay.addWidget(self.ctx_bar)

        self.chat = ChatView()
        self.chat.send_requested.connect(self._on_send)
        self.chat.forward_requested.connect(self._on_forward)
        r_lay.addWidget(self.chat)

        emo_bar = QHBoxLayout()
        btn_emo = QPushButton("Emoji")
        btn_emo.clicked.connect(self._open_emoji)
        emo_bar.addWidget(btn_emo)
        emo_bar.addStretch()
        r_lay.addLayout(emo_bar)

        split = QSplitter(Qt.Horizontal)
        split.addWidget(left); split.addWidget(right)
        split.setSizes([240, 620])
        self.setCentralWidget(split)
        self.statusBar().showMessage("Sẵn sàng")

    # --- API cho main.py ---
    def set_status(self, text): self.statusBar().showMessage(text)

    def upsert_peer(self, peer_id, name, avatar, ip, port, online=True):
        self._peers[peer_id] = dict(name=name, avatar=avatar, ip=ip, port=port, online=online)
        self.peer_list.blockSignals(True)
        self.peer_list.clear()
        for pid, d in self._peers.items():
            st = "Online" if d["online"] else "Offline"
            item = QListWidgetItem(self._icon(d["avatar"]), f"{d['name']} ({st})")
            item.setData(Qt.UserRole, pid)
            self.peer_list.addItem(item)
            if pid == self._active_id:
                self.peer_list.setCurrentItem(item)
        self.peer_list.blockSignals(False)

    def set_peer_online(self, peer_id, online):
        if peer_id in self._peers:
            d = self._peers[peer_id]
            self.upsert_peer(peer_id, d["name"], d["avatar"], d["ip"], d["port"], online)

    def set_reply_target(self, msg):
        self._forward_msg, self._reply_to = None, msg
        self.ctx_lbl.setText(f"Reply {msg.get('sender_name', '')}: {msg.get('content', '')[:40]}")
        self.ctx_bar.show()

    def clear_context(self):
        self._reply_to = self._forward_msg = None
        self.ctx_bar.hide()

    # --- Nội bộ ---
    def _on_connect(self):
        ip = self.ip_in.text().strip()
        if ip and self.port_in.text().isdigit():
            self.connect_requested.emit(ip, int(self.port_in.text()))
            self.set_status(f"Đang kết nối {ip}:{self.port_in.text()}...")

    def _on_peer_changed(self, cur, _prev):
        if not cur: return
        pid = cur.data(Qt.UserRole)
        self._active_id = pid
        d = self._peers.get(pid, {})
        self.header.setText(f"{d.get('name', pid)} ({'Online' if d.get('online') else 'Offline'})")
        if self._forward_msg:
            msg = self._forward_msg
            self.clear_context()
            self.forward_message_requested.emit(pid, msg)
        else:
            self.peer_selected.emit(pid)

    def _on_send(self, content, reply_to):
        if not self._active_id:
            return self.set_status("Chưa chọn peer")
        rid = reply_to if reply_to is not None else (self._reply_to.get("message_id") if self._reply_to else None)
        self.clear_context()
        self.send_message_requested.emit(self._active_id, content, rid)

    def _on_forward(self, msg):
        self._reply_to, self._forward_msg = None, msg
        self.ctx_lbl.setText(f"Chọn peer để forward: {msg.get('content', '')[:40]}")
        self.ctx_bar.show()

    def _open_emoji(self):
        menu = QMenu(self)

        panel = QWidget(menu)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        for title, items in EMOJI_GROUPS.items():
            lbl = QLabel(title)
            lbl.setStyleSheet("font-size: 11px; color: #64748B; font-weight: 600;")
            lay.addWidget(lbl)

            scroll = QScrollArea(panel)
            scroll.setWidgetResizable(True)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setFixedHeight(42)
            scroll.setFrameShape(QFrame.NoFrame)

            row_w = QWidget()
            row = QHBoxLayout(row_w)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(4)

            for e in items:
                btn = QPushButton(e)
                btn.setFixedSize(32, 32)
                btn.setFlat(True)
                btn.clicked.connect(lambda _=False, x=e, m=menu: (self.chat.input.insert(x), m.close()))
                row.addWidget(btn)

            scroll.setWidget(row_w)
            lay.addWidget(scroll)

        action = QWidgetAction(menu)
        action.setDefaultWidget(panel)
        menu.addAction(action)
        menu.exec(self.cursor().pos())