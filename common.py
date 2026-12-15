"""Wspólne elementy: konfiguracja, baza zadań (SQLite)
i wysyłanie na kolejkę (RabbitMQ)."""

import json
import os
import sqlite3
from datetime import datetime

import pika

# --- Konfiguracja -----------------------------------------------------------
RABBIT_HOST = os.getenv("RABBIT_HOST", "localhost")
QUEUE_NAME = "people_count"
DB_PATH = "tasks.db"
UPLOAD_DIR = "uploads"  # zdjęcia przesłane przez POST
OUTPUT_DIR = "output"  # zdjęcia z narysowanymi prostokątami

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)


# --- Baza zadań -------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as db:
        db.execute(
            "PRAGMA journal_mode=WAL"
        )  # wielu workerów pisze jednocześnie
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id           TEXT PRIMARY KEY,
                source_type  TEXT,      -- local / url / upload
                source       TEXT,      -- ścieżka albo URL
                status       TEXT,      -- queued / processing / done / error
                people_count INTEGER,
                output_path  TEXT,
                error        TEXT,
                created_at   TEXT,
                finished_at  TEXT
            )""")


def now():
    return datetime.now().isoformat(timespec="seconds")


def create_task(task_id, source_type, source):
    with get_db() as db:
        db.execute(
            "INSERT INTO tasks (id, source_type, source, status, created_at)"
            " VALUES (?, ?, ?, 'queued', ?)",
            (task_id, source_type, source, now()),
        )


def update_task(task_id, **fields):
    cols = ", ".join(f"{k} = ?" for k in fields)
    with get_db() as db:
        db.execute(
            f"UPDATE tasks SET {cols} WHERE id = ?",
            (*fields.values(), task_id),
        )


def get_task(task_id):
    with get_db() as db:
        row = db.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
    return dict(row) if row else None


# --- Kolejka ----------------------------------------------------------------
def connect():
    conn = pika.BlockingConnection(pika.ConnectionParameters(host=RABBIT_HOST))
    channel = conn.channel()
    channel.queue_declare(queue=QUEUE_NAME, durable=True)
    return conn, channel


def publish(message: dict):
    conn, channel = connect()
    channel.basic_publish(
        exchange="",
        routing_key=QUEUE_NAME,
        body=json.dumps(message),
        properties=pika.BasicProperties(delivery_mode=2),  # wiadomość trwała
    )
    conn.close()
