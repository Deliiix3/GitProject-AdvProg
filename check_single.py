"""Wysyła pojedynczy URL lub lokalny plik (np. z images/) do API,
automatycznie pobiera task_id i czeka na wynik z /api/tasks/<task_id>.

Użycie:
    python check_single.py https://ultralytics.com/images/bus.jpg
    python check_single.py images/zdjecie.jpg
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "http://127.0.0.1:5000"


def get_json(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Błąd HTTP {e.code}: {body}")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(
            "Użycie:\n"
            "  python check_single.py <url>\n"
            "  python check_single.py images/<plik.jpg>"
        )

    target = sys.argv[1]
    if target.startswith(("http://", "https://")):
        query = urllib.parse.urlencode({"url": target})
        endpoint = f"{BASE_URL}/api/count/url?{query}"
    else:
        query = urllib.parse.urlencode({"path": target})
        endpoint = f"{BASE_URL}/api/count/local?{query}"

    queued = get_json(endpoint)
    task_id = queued["task_id"]
    print(f"Wysłano zadanie, task_id = {task_id}")

    status_url = f"{BASE_URL}/api/tasks/{task_id}"
    while True:
        task = get_json(status_url)
        if task["status"] in ("done", "error"):
            print(json.dumps(task, indent=2, ensure_ascii=False))
            break
        time.sleep(0.5)


if __name__ == "__main__":
    main()
