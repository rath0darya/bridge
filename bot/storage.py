import sqlite3
from datetime import datetime
from typing import Optional


def init_db(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS devices (
                device_id TEXT PRIMARY KEY,
                paired_at TEXT NOT NULL,
                last_seen TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                command TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def upsert_device(db_path: str, device_id: str, last_seen: Optional[str] = None) -> None:
    with sqlite3.connect(db_path) as conn:
        paired_at = datetime.utcnow().isoformat()
        conn.execute(
            """
            INSERT INTO devices (device_id, paired_at, last_seen)
            VALUES (?, ?, ?)
            ON CONFLICT(device_id) DO UPDATE SET last_seen = excluded.last_seen
            """,
            (device_id, paired_at, last_seen),
        )
        conn.commit()


def update_last_seen(db_path: str, device_id: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "UPDATE devices SET last_seen = ? WHERE device_id = ?",
            (datetime.utcnow().isoformat(), device_id),
        )
        conn.commit()


def get_device_last_seen(db_path: str, device_id: str) -> Optional[str]:
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(
            "SELECT last_seen FROM devices WHERE device_id = ?",
            (device_id,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def add_audit_log(
    db_path: str,
    command_id: str,
    device_id: str,
    user_id: int,
    command: str,
    status: str,
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (command_id, device_id, user_id, command, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (command_id, device_id, user_id, command, status, datetime.utcnow().isoformat()),
        )
        conn.commit()
