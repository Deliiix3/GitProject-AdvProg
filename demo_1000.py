"""Demo na prezentację: kolejkuje 1000 zdjęć przez API
i czeka na wyniki.

    python demo_1000.py images        # zdjęcia z folderu (do 1000)
    python demo_1000.py images 1000 "https://.../zdjecie.jpg"
    # (dodatkowo co 10. zadanie idzie przez URL)

Zdjęcia są wysyłane trzema endpointami (local, upload i, jeśli podasz
adres, url), żeby pokazać, że każdy działa przez kolejkę.
"""

import json
import mimetypes
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

API = "http://localhost:5000/api"
SAMPLE_URL = None  # ustawiany z 3. argumentu


def get(path):
    with urllib.request.urlopen(API + path, timeout=30) as r:
        return json.load(r)


def upload(file_path):
    boundary = uuid.uuid4().hex
    mime = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    with open(file_path, "rb") as f:
        data = f.read()
    body = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="image"; '
            f'filename="{os.path.basename(file_path)}"\r\n'
            f"Content-Type: {mime}\r\n\r\n"
        ).encode()
        + data
        + f"\r\n--{boundary}--\r\n".encode()
    )
    req = urllib.request.Request(
        API + "/count/upload",
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def send(i, file_path):
    if SAMPLE_URL and i % 10 == 0:  # co 10. zdjęcie – przez URL
        return get("/count/url?url=" + urllib.parse.quote(SAMPLE_URL, safe=""))
    if i % 2 == 0:  # połowa – przez upload (POST)
        return upload(file_path)
    return get(
        "/count/local?path=" + urllib.parse.quote(os.path.abspath(file_path))
    )


def main():
    global SAMPLE_URL
    SAMPLE_URL = sys.argv[3] if len(sys.argv) > 3 else None
    folder = sys.argv[1] if len(sys.argv) > 1 else "images"
    total = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    files = sorted(
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp"))
    )
    if not files:
        sys.exit(f"Brak zdjęć w folderze {folder}")

    print(f"Kolejkuję {total} zdjęć...")
    start = time.time()
    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(
            pool.map(lambda i: send(i, files[i % len(files)]), range(total))
        )
    task_ids = [r["task_id"] for r in results]
    print(f"Zakolejkowano {len(task_ids)} zadań w {time.time() - start:.1f} s")

    print("Czekam na wyniki (podgląd wykresów: http://localhost:15672)...")
    while True:
        statuses = [get(f"/tasks/{t}")["status"] for t in task_ids]
        done = sum(s in ("done", "error") for s in statuses)
        print(f"  gotowe: {done}/{total}")
        if done == total:
            break
        time.sleep(2)

    tasks = [get(f"/tasks/{t}") for t in task_ids]
    ok = [t for t in tasks if t["status"] == "done"]
    print(f"\nZakończono w {time.time() - start:.1f} s")
    print(f"Poprawnie: {len(ok)}, błędy: {total - len(ok)}")
    print(f"Łącznie wykryto osób: {sum(t['people_count'] for t in ok)}")


if __name__ == "__main__":
    main()
