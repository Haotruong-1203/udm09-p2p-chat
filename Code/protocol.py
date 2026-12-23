import json
import time
import uuid

FIELDS = {
    "chat": {
        "message_id": str,
        "sender_id": str,
        "sender_name": str,
        "avatar": str,
        "content": str,
        "reply_to": (str, type(None)),
        "forwarded_from": (str, type(None)),
        "timestamp": (int, float),
    },
    "hello": {
        "sender_id": str,
        "sender_name": str,
        "avatar": str,
        "tcp_port": int,
    },
}


def make_chat(me, content, reply_to=None, forwarded_from=None):
    return {
        "type": "chat",
        "message_id": str(uuid.uuid4()),
        "sender_id": me["sender_id"],
        "sender_name": me["sender_name"],
        "avatar": me["avatar"],
        "content": content,
        "reply_to": reply_to,
        "forwarded_from": forwarded_from,
        "timestamp": time.time(),
    }


def make_hello(me):
    return {"type": "hello", **me}


def encode(msg: dict) -> bytes:
    return (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")


def decode(line: bytes) -> dict | None:
    try:
        msg = json.loads(line.decode("utf-8"))
        fields = FIELDS[msg["type"]]
        if all(key in msg and isinstance(msg[key], kind) for key, kind in fields.items()):
            return msg
    except (ValueError, KeyError, TypeError, RecursionError):
        pass
    return None
