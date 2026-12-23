import sys
import uuid

from PySide6.QtWidgets import QApplication

import protocol
import storage
from gui import MainWindow


def main():
    app = QApplication(sys.argv)
    me = {"sender_id": str(uuid.uuid4()), "sender_name": "Tôi", "avatar": "1.png", "tcp_port": 5000}
    window = MainWindow()

    def on_send(content, reply_to):
        msg = protocol.make_chat(me, content, reply_to)
        storage.save("fake", msg)
        window.chat.add_message(msg, True)

    window.chat.send_requested.connect(on_send)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
