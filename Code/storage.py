
import sqlite3
from pathlib import Path

# Database được đặt cùng thư mục với storage.py
DB_PATH = Path(__file__).resolve().parent / "chat_history.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                peer_id TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save(peer_id, msg):
    if not isinstance(peer_id, str) or not peer_id.strip():
        raise ValueError("peer_id không hợp lệ")

    if not isinstance(msg, dict):
        raise ValueError("Tin nhắn phải là dictionary")

    content = msg.get("content", msg.get("text", ""))

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Nội dung tin nhắn không hợp lệ")

    timestamp = msg.get("timestamp")

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO messages (peer_id, content, timestamp)
            VALUES (?, ?, ?)
            """,
            (peer_id, content, timestamp)
        )


def history(peer_id) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, peer_id, content, timestamp, created_at
            FROM messages
            WHERE peer_id = ?
            ORDER BY id ASC
            """,
            (peer_id,)
        ).fetchall()

    return [dict(row) for row in rows]


init_db()
