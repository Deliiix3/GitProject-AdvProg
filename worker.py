"""Konsumer kolejki. Uruchomienie N równoległych konsumerów:

python worker.py 8
"""

import json
import os
import sys
import urllib.request
from multiprocessing import Process

import cv2
import numpy as np

from common import OUTPUT_DIR, QUEUE_NAME, connect, init_db, now, update_task
from detector import detect_people, get_detector, prepare


def load_image(source_type, source):
    if source_type == "url":
        req = urllib.request.Request(
            source, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = np.frombuffer(resp.read(), dtype=np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    else:  # local / upload
        image = cv2.imread(source)
    if image is None:
        raise ValueError("Nie udało się wczytać zdjęcia")
    return image


def handle_message(channel, method, properties, body):
    msg = json.loads(body)
    task_id = msg["task_id"]
    update_task(task_id, status="processing")
    try:
        image = load_image(msg["type"], msg["source"])
        count, result_image = detect_people(image)
        out_path = os.path.abspath(
            os.path.join(OUTPUT_DIR, f"{task_id}-{count}.jpg")
        )
        cv2.imwrite(out_path, result_image)
        update_task(
            task_id,
            status="done",
            people_count=count,
            output_path=out_path,
            finished_at=now(),
        )
        print(f"[{os.getpid()}] {task_id}: {count} osób -> {out_path}")
    except Exception as e:
        update_task(task_id, status="error", error=str(e), finished_at=now())
        print(f"[{os.getpid()}] {task_id}: błąd – {e}")
    channel.basic_ack(
        delivery_tag=method.delivery_tag
    )  # potwierdzenie przetworzenia


def run_worker():
    cv2.setNumThreads(
        1
    )  # każdy proces na jednym rdzeniu – równoległość daje liczba workerów
    get_detector()  # model ładuje się raz, przy starcie workera
    conn, channel = connect()
    channel.basic_qos(prefetch_count=1)  # worker bierze 1 zadanie naraz
    channel.basic_consume(queue=QUEUE_NAME, on_message_callback=handle_message)
    print(f"Worker {os.getpid()} czeka na zadania...")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        conn.close()


if __name__ == "__main__":
    init_db()
    prepare()  # pobiera model (tylko za pierwszym razem)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    workers = [Process(target=run_worker) for _ in range(n)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
