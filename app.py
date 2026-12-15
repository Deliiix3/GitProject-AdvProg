"""API (Flask). Każdy endpoint wrzuca zadanie na kolejkę
i od razu zwraca jego ID.

GET  /api/count/local?path=<ścieżka>   – zdjęcie z dysku
GET  /api/count/url?url=<adres>        – zdjęcie z Internetu
POST /api/count/upload  (pole "image") – przesłanie zdjęcia
GET  /api/tasks/<id>                   – status zadania i wynik
"""

import os
import uuid

from flask import Flask, jsonify, request

from common import (
    UPLOAD_DIR,
    create_task,
    get_task,
    init_db,
    publish,
    update_task,
)

app = Flask(__name__)
init_db()


def enqueue(source_type, source):
    task_id = str(uuid.uuid4())
    create_task(task_id, source_type, source)
    try:
        publish({"task_id": task_id, "type": source_type, "source": source})
    except Exception as e:
        update_task(task_id, status="error", error=f"Brak kolejki: {e}")
        return jsonify({"error": "Kolejka jest niedostępna"}), 503
    return jsonify({"task_id": task_id, "status": "queued"}), 202


@app.get("/api/count/local")
def count_local():
    path = request.args.get("path")
    if not path:
        return jsonify({"error": "Brak parametru 'path'"}), 400
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        return jsonify({"error": f"Plik nie istnieje: {path}"}), 404
    return enqueue("local", path)


@app.get("/api/count/url")
def count_url():
    url = request.args.get("url")
    if not url or not url.startswith(("http://", "https://")):
        return (
            jsonify({"error": "Podaj poprawny parametr 'url' (http/https)"}),
            400,
        )
    return enqueue("url", url)


@app.post("/api/count/upload")
def count_upload():
    file = request.files.get("image")
    if file is None or file.filename == "":
        return jsonify({"error": "Wyślij plik w polu 'image'"}), 400
    ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
    path = os.path.abspath(os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}{ext}"))
    file.save(path)
    return enqueue("upload", path)


@app.get("/api/tasks/<task_id>")
def task_status(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "Nie ma takiego zadania"}), 404
    return jsonify(task)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)
