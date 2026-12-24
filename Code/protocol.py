import json
import time
import uuid

FIELDS = {
    # gói tin nhán cuộc trò chuyện.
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
    # gói tin chào hỏi khi phát hiện peer.
    "hello": {
        "sender_id": str,
        "sender_name": str,
        "avatar": str,
        "tcp_port": int,
    },
    # gói tin thông báo ngắt kết nối.
    "bye":{
        "sender_id": str,
        "reason": (str, type(None)),
    },
    # gói tin xác nhận trạng thái nhận/xử lý gói tin.
    "ack":{
        "message_id": str,
        "sender_id": str,
        "status": str,
    },
    # gói tin yêu cầu gửi dữ liệu ảnh đại diện.
    "avatar_req":{
        "sender_id": str,
        "avatar_hash": str,
    },
    # gói tin phản hồi kèm dũ liệu ảnh đại diện.
    "avatar_res":{
        "sender_id": str,
        "avatar_hash": str,
        "image_format": bytes,
        "image_data": bytes,
    },
    # gói tin báo lỗi không hợp lệ hoặc xử lý thất bại.
    "error":{
        "sender_id": str,
        "error_code": int,
        "error_message": str,
    }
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


