_messages = {}


def save(peer_id, msg):
    _messages.setdefault(peer_id, []).append(msg)


def history(peer_id) -> list[dict]:
    return list(_messages.get(peer_id, []))
