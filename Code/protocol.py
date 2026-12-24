import json
import time
import uuid
import struct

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
        "image_format": str,
        "image_data": str,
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
def make_hello(me, tcp_port):
    return {
        "type": "hello",
        "sender_id": me["sender_id"],
        "sender_name": me["sender_name"],
        "avatar": me["avatar"],
        "tcp_port": tcp_port,
    }
def make_bye(me, reason=None):
    return {
        "type": "bye",
        "sender_id": me["sender_id"],
        "reason": reason,
    }
def make_ack(me, message_id, status):
    return {
        "type": "ack",
        "message_id": message_id,
        "sender_id": me["sender_id"],
        "status": status,
    }
def make_avatar_req(me, avatar_hash):
    return {
        "type": "avatar_req",
        "sender_id": me["sender_id"],
        "avatar_hash": avatar_hash,
    }
def make_avatar_res(me, avatar_hash, image_format, image_data):
    return {
        "type": "avatar_res",
        "sender_id": me["sender_id"],
        "avatar_hash": avatar_hash,
        "image_format": image_format,
        "image_data": image_data,
    }
def make_error(me, error_code, error_message):
    return {
        "type": "error",
        "sender_id": me["sender_id"],
        "error_code": error_code,
        "error_message": error_message,
    }


def validate_message(msg):
    if not isinstance(msg,dict):
        return False, "Đây Không Phải Là dict"

    msg_type = msg.get("type")
    if msg_type not in FIELDS:
        return False,"msg không hợp lệ !"
    schema = FIELDS[msg_type]

    msg_fields = set(msg.keys()) - {"type"}
    if msg_fields != set(schema.keys()):
        return False,"Sai danh sách trường dữ liệu."

    for field, expected_type in schema.items():
        val = msg[field]
        # tránh lỗi python nhận true và false thành int 0,1
        if expected_type in (int,(int,float)) and isinstance(val,bool):
            return False, f"Trường '{field}' không được là bool"
        # kiểm tra đúng kiểu dữ liệu
        if not isinstance(val, expected_type):
            return False,"Sai kiểu"
    return True,None 

MAX_FRAME_SIZE = 4 * 1024 * 1024 # giới hạn tối đa 4mb
def encode(msg):
    # chuyển sang định dạng Json-UTF8
    json_byte = json.dumps(msg,ensure_ascii=False).encode("utf-8")
    len_json = len(json_byte)
    if len_json > MAX_FRAME_SIZE:
        raise ValueError("gói tin quá lớn")
    # chuyển độ dài của Json thành 4byte
    header = len_json.to_bytes(4,"big")
    return header + json_byte

# đọc đến khi nhận đủ n byte 
def recv_exact(sock, n):
    data = bytearray()
    while len(data) < n:
        chunk =  sock.recv(n - len(data))
        if not chunk:
            return None
        data.extend(chunk)
    return bytes(data)

def decode(sock):
    # đọc 4 byte đầu tiên 
    header = recv_exact(sock, 4)
    if header is None:
        return None

    # giải mã độ dài của gói tin Json
    json_len = int.from_bytes(header, byteorder="big")

    # kiểm tra độ dài gói tin có hợp lệ không
    if json_len == 0 or json_len > MAX_FRAME_SIZE:
        raise ValueError("gói tin quá lớn")

    # đọc chính xác số byte của gói tin Json
    load = recv_exact(sock, json_len)
    if load is None:
        return None
    
    # giải mã Json sang dict
    msg = json.loads(load.decode("utf-8"))

    # kiểm tra tính hợp lệ của gói tin
    oke,err = validate_message(msg)
    if not oke:
        raise ValueError(f"Gói tin không hợp lệ:{err}")

    return msg



















