"""Wysyła wszystkie zdjęcia z podanego folderu (domyślnie images/),
pojedynczy plik lokalny albo URL do API jednocześnie, pobiera task_id
i czeka na zakończenie wszystkich zadań.

Użycie:
    python check_single.py                  # cały folder images/
    python check_single.py images           # cały wskazany folder
    python check_single.py images/foto.jpg  # pojedynczy plik
    python check_single.py https://...      # pojedynczy URL
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "http://127.0.0.1:5000"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def get_json(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Błąd HTTP {e.code}: {body}")


def collect_targets(target: str) -> list[tuple[str, str]]:
    if target.startswith(("http://", "https://")):
        return [("url", target)]

    if os.path.isdir(target):
        files = []
        for name in sorted(os.listdir(target)):
            full_path = os.path.abspath(os.path.join(target, name))
            ext = os.path.splitext(name)[1].lower()
            if os.path.isfile(full_path) and ext in IMAGE_EXTS:
                files.append(("local", full_path))
        if not files:
            raise SystemExit(f"Brak zdjęć w folderze: {target}")
        return files

    if os.path.isfile(target):
        return [("local", os.path.abspath(target))]

    raise SystemExit(f"Ścieżka nie istnieje: {target}")


def enqueue_all(targets: list[tuple[str, str]]) -> dict[str, str]:
    pending = {}
    for source_type, source in targets:
        if source_type == "url":
            query = urllib.parse.urlencode({"url": source})
            endpoint = f"{BASE_URL}/api/count/url?{query}"
            label = source
        else:
            query = urllib.parse.urlencode({"path": source})
            endpoint = f"{BASE_URL}/api/count/local?{query}"
            label = os.path.basename(source)

        queued = get_json(endpoint)
        task_id = queued["task_id"]
        pending[task_id] = label
        print(f"[queued] {label} -> task_id={task_id}")
    return pending


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "images"
    targets = collect_targets(target)

    start = time.time()
    print(f"Wysyłanie {len(targets)} zdjęć na kolejkę...")
    pending = enqueue_all(targets)

    done_tasks = []
    error_tasks = []

    while pending:
        for task_id in list(pending):
            task = get_json(f"{BASE_URL}/api/tasks/{task_id}")
            status = task["status"]
            if status == "done":
                label = pending.pop(task_id)
                done_tasks.append(task)
                print(
                    f"[done]   {label}: {task['people_count']} osób "
                    f"-> {task['output_path']}"
                )
            elif status == "error":
                label = pending.pop(task_id)
                error_tasks.append(task)
                print(f"[error]  {label}: {task['error']}")
        if pending:
            time.sleep(0.5)

    elapsed = time.time() - start
    total_people = sum(t["people_count"] or 0 for t in done_tasks)
    print(
        f"\nPodsumowanie: {len(done_tasks)} ukończonych, "
        f"{len(error_tasks)} błędów, łącznie {total_people} osób "
        f"({elapsed:.2f}s)."
    )


if __name__ == "__main__":
    main()
