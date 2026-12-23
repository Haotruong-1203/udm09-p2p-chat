class Discovery:
    def __init__(self, me, on_peer_found, on_peer_lost):
        self.me = me
        self.on_peer_found = on_peer_found
        self.on_peer_lost = on_peer_lost

    def start(self):
        pass

    def stop(self):
        pass
