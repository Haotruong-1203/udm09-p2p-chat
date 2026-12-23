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
