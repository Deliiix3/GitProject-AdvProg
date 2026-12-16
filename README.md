# Liczenie osób na zdjęciu – API z kolejką (wersja na 5)

**Technologie:** Python, Flask (API), RabbitMQ + pika (kolejka), OpenCV (wykrywanie osób), SQLite (statusy zadań, wbudowany w Pythona).

**Wykrywanie osób:** gotowe, wytrenowane modele uruchamiane przez moduł `cv2.dnn` z OpenCV. Domyślnie sieć **YOLOX** (ONNX). Do wyboru są też modele z [TensorFlow Object Detection API](https://github.com/opencv/opencv/wiki/TensorFlow-Object-Detection-API) oraz klasyczny HOG + SVM z [artykułu thedatafrog](https://thedatafrog.com/en/articles/human-detection-video/). Zdjęcie jest dodatkowo dzielone na kafelki (2x2), dzięki czemu wykrywane są też małe osoby w tłumie. Nakładające się ramki usuwa Non-Maximum Suppression. Wokół każdej osoby rysowany jest prostokąt, a wynikowe zdjęcie zapisuje się w `output/`.

Modele pobierają się same przy pierwszym uruchomieniu `python worker.py` do folderu `models/` (YOLOX-m to ok. 100 MB, potrzebny jest internet).

## Wybór modelu

Model i ustawienia wybierasz zmiennymi środowiskowymi przed uruchomieniem `worker.py`:

| Zmienna | Wartości | Domyślnie |
|---|---|---|
| `PEOPLE_MODEL` | `yolox_m`, `yolox_s`, `faster_rcnn`, `ssd_mobilenet`, `hog` | `yolox_m` |
| `PEOPLE_TILES` | `1` (bez kafelków), `2` (2x2), `3` (3x3) | `2` |
| `PEOPLE_CONF` | próg pewności 0-1 | `0.4` |

```bash
# dokładnie (domyślnie)
python worker.py 4

# szybciej, np. do demo na 1000 zdjęć
PEOPLE_MODEL=yolox_s PEOPLE_TILES=1 python worker.py 8
```

Na Windowsie w PowerShellu: `$env:PEOPLE_MODEL="yolox_s"; $env:PEOPLE_TILES="1"; python worker.py 8`.

Przybliżone czasy jednego zdjęcia na jednym rdzeniu (zdjęcia 0,5-5 Mpx): `yolox_m` 2x2 ok. 8 s, `yolox_m` 3x3 ok. 15 s, `yolox_s` 2x2 ok. 3 s, `yolox_s` bez kafelków poniżej 1 s. Modele `faster_rcnn` i `ssd_mobilenet` pobierają się z TensorFlow Model Zoo.

## Struktura

| Plik | Co robi |
|---|---|
| `app.py` | API: 3 endpointy kolejkujące i endpoint statusu |
| `worker.py` | konsumer kolejki; `python worker.py 8` uruchamia 8 równoległych konsumerów |
| `detector.py` | wykrywanie osób gotowymi modelami (YOLOX, TensorFlow, HOG), kafelkowanie, rysowanie prostokątów |
| `common.py` | konfiguracja, baza zadań SQLite, wysyłanie na kolejkę |
| `demo_1000.py` | skrypt na prezentację: kolejkuje 1000 zdjęć przez API |
| `docker-compose.yml` | RabbitMQ z dashboardem |

## Endpointy

| Metoda | Adres | Opis |
|---|---|---|
| GET | `/api/count/local?path=<ścieżka>` | zdjęcie z dysku → zwraca `task_id` |
| GET | `/api/count/url?url=<adres>` | zdjęcie z Internetu → zwraca `task_id` |
| POST | `/api/count/upload` (form-data, pole `image`) | przesłane zdjęcie → zwraca `task_id` |
| GET | `/api/tasks/<task_id>` | status (`queued` / `processing` / `done` / `error`) i `people_count` |

## Uruchomienie

```bash
# 1. Zależności
pip install -r requirements.txt

# 2. RabbitMQ z dashboardem (Docker)
docker compose up -d
#    bez Dockera (Mac):  brew install rabbitmq && brew services start rabbitmq
#    dashboard (Management Plugin) jest wtedy włączony domyślnie
#    dashboard: http://localhost:15672   login: guest / guest

# 3. API (terminal 1)
python app.py

# 4. Konsumery (terminal 2): tyle, ile masz rdzeni, np. 8
python worker.py 8
```

## Przykłady

```bash
curl "http://localhost:5000/api/count/local?path=images/ludzie.jpg"
# {"status": "queued", "task_id": "6c57..."}

curl "http://localhost:5000/api/count/url?url=https://adres.pl/zdjecie.jpg"

curl -X POST -F "image=@images/ludzie.jpg" http://localhost:5000/api/count/upload

curl http://localhost:5000/api/tasks/6c57...
# {"status": "done", "people_count": 4, "output_path": ".../output/6c57....jpg", ...}
```

## Prezentacja (1000 zdjęć + wykresy)

1. Wrzuć kilka lub kilkanaście zdjęć z ludźmi do folderu `images/` (skrypt będzie je powtarzał, aż uzbiera 1000).
2. Otwórz dashboard http://localhost:15672, zakładka **Queues → people_count**. Widać tam wykresy *Queued messages* i *Message rates* (publish / deliver / ack).
3. Uruchom `PEOPLE_MODEL=yolox_s PEOPLE_TILES=1 python worker.py 8` (szybszy wariant na demo; albo więcej workerów, zależnie od liczby rdzeni).
4. W osobnym terminalu:
   ```bash
   python demo_1000.py images 1000 "https://adres-dowolnego-zdjecia.jpg"
   ```
   3. argument (adres zdjęcia) jest opcjonalny. Gdy go podasz, co 10. zadanie pójdzie przez endpoint `/url`, połowa przez `/upload`, a reszta przez `/local`.
5. Na dashboardzie widać skok publikowania (1000 wiadomości), a potem równomierne konsumowanie przez wszystkich konsumerów. Liczba konsumerów jest widoczna w zakładce *Consumers*.

**Wskazówka:** żeby lepiej było widać kolejkę na wykresie, najpierw zakolejkuj 1000 zdjęć z wyłączonymi workerami, a dopiero potem uruchom `python worker.py 8`.
