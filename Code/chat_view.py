from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QListWidget, QPushButton, QVBoxLayout, QWidget


class ChatView(QWidget):
    send_requested = Signal(str, object)
    forward_requested = Signal(dict)

    def __init__(self):
        super().__init__()
        self.messages = QListWidget()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Nhập tin...")
        button = QPushButton("Gửi")
        button.clicked.connect(self._send)
        self.input.returnPressed.connect(self._send)
        row = QHBoxLayout()
        row.addWidget(self.input)
        row.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.messages)
        layout.addLayout(row)

    def add_message(self, msg: dict, is_me: bool):
        name = "Bạn" if is_me else msg["sender_name"]
        self.messages.addItem(f"{name}: {msg['content']}")
        self.messages.scrollToBottom()

    def load_history(self, messages: list):
        self.messages.clear()
        for msg in messages:
            self.add_message(msg, msg.get("is_me", False))

    def _send(self):
        text = self.input.text().strip()
        if text:
            self.input.clear()
            self.send_requested.emit(text, None)
