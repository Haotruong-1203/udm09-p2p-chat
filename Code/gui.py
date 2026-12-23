from PySide6.QtWidgets import QHBoxLayout, QListWidget, QMainWindow, QWidget

from chat_view import ChatView


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UDM_09 Chat P2P")
        self.resize(800, 500)
        self.peers = QListWidget()
        self.peers.setFixedWidth(200)
        self.peers.addItem("Peer giả")
        self.chat = ChatView()
        root = QWidget()
        layout = QHBoxLayout(root)
        layout.addWidget(self.peers)
        layout.addWidget(self.chat)
        self.setCentralWidget(root)
