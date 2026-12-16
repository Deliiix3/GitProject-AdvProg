import json
import os
import sqlite3
from typing import Optional

from app.models import User

DB_PATH = os.getenv("USERS_DB_PATH", "users.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL,
                roles TEXT NOT NULL
            )
            """
        )
        conn.commit()


def get_user_by_username(username: str) -> Optional[User]:
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, username, hashed_password, roles FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    if row is None:
        return None
    return User(
        id=row["id"],
        username=row["username"],
        hashed_password=row["hashed_password"],
        roles=json.loads(row["roles"]),
    )


def create_user(username: str, hashed_password: str, roles: list[str]) -> User:
    with _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO users (username, hashed_password, roles) VALUES (?, ?, ?)",
            (username, hashed_password, json.dumps(roles)),
        )
        conn.commit()
        user_id = cursor.lastrowid
    return User(
        id=user_id,
        username=username,
        hashed_password=hashed_password,
        roles=roles,
    )
