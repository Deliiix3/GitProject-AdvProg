"""Wykrywanie osób na zdjęciu gotowymi, wytrenowanymi modelami.

Model wybiera zmienna środowiskowa PEOPLE_MODEL:

  yolox_m (domyślny), yolox_s - sieć YOLOX (ONNX, uruchamiana przez
      cv2.dnn); najlepsza na zdjęciach z wieloma osobami
  faster_rcnn, ssd_mobilenet - modele z TensorFlow Object Detection API
      (https://github.com/opencv/opencv/wiki/TensorFlow-Object-Detection-API)
  hog - klasyczny HOG + SVM wbudowany w OpenCV
      (https://thedatafrog.com/en/articles/human-detection-video/)

Modele pobierają się same przy pierwszym uruchomieniu do folderu models/.

Dodatkowe ustawienia (zmienne środowiskowe):
  PEOPLE_TILES - na ile części kafelkować zdjęcie (domyślnie 2 = 2x2).
      Kafelki pomagają wykryć małe osoby w tłumie; 1 wyłącza kafelkowanie
      (szybciej).
  PEOPLE_CONF - próg pewności detekcji (domyślnie 0.4).
"""

import os
import shutil
import tarfile
import urllib.request
from functools import lru_cache

import cv2
import numpy as np

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")

MODEL_NAME = os.getenv("PEOPLE_MODEL", "yolox_m")
TILES = int(os.getenv("PEOPLE_TILES", "2"))
CONF = float(os.getenv("PEOPLE_CONF", "0.4"))

MAX_SIDE = 2560  # większe zdjęcia są zmniejszane (szybsza analiza)
NMS_THRESHOLD = 0.45
PERSON_ID = 1  # numer klasy "person" w modelach TensorFlow (COCO)

YOLOX_URL = (
    "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/"
    "0.1.1rc0/{}.onnx"
)
TF_ZOO_URL = (
    "https://download.tensorflow.org/models/object_detection/{}.tar.gz"
)
OPENCV_CONFIG_URL = (
    "https://raw.githubusercontent.com/opencv/opencv_extra/4.x/"
    "testdata/dnn/{}.pbtxt"
)

# nazwa -> (nazwa w TensorFlow Model Zoo, rozmiar wejścia sieci)
TF_MODELS = {
    "ssd_mobilenet": ("ssd_mobilenet_v2_coco_2018_03_29", (300, 300)),
    "faster_rcnn": ("faster_rcnn_inception_v2_coco_2018_01_28", (800, 600)),
}


# ---------- pobieranie modeli ----------


def download(url, destination):
    if os.path.exists(destination):
        return
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    print(f"Pobieram {os.path.basename(destination)} ...", flush=True)
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0"}
    )
    part = destination + ".part"
    with urllib.request.urlopen(request, timeout=60) as response:
        with open(part, "wb") as out:
            shutil.copyfileobj(response, out)
    os.replace(part, destination)


def download_tf_graph(url, destination):
    """Pobiera archiwum z Model Zoo i wyciąga z niego frozen graph."""
    if os.path.exists(destination):
        return
    archive = destination + ".tar.gz"
    download(url, archive)
    with tarfile.open(archive) as tar:
        member = next(
            m
            for m in tar.getmembers()
            if m.name.endswith("frozen_inference_graph.pb")
        )
        with tar.extractfile(member) as source:
            with open(destination, "wb") as out:
                shutil.copyfileobj(source, out)
    os.remove(archive)


def prepare(model_name=MODEL_NAME):
    """Pobiera pliki modelu (jeśli ich brakuje). Zwraca ich ścieżki."""
    if model_name in ("yolox_s", "yolox_m"):
        path = os.path.join(MODEL_DIR, f"{model_name}.onnx")
        download(YOLOX_URL.format(model_name), path)
        return (path,)
    if model_name in TF_MODELS:
        zoo_name, _ = TF_MODELS[model_name]
        pb = os.path.join(MODEL_DIR, f"{zoo_name}.pb")
        pbtxt = os.path.join(MODEL_DIR, f"{zoo_name}.pbtxt")
        download_tf_graph(TF_ZOO_URL.format(zoo_name), pb)
        download(OPENCV_CONFIG_URL.format(zoo_name), pbtxt)
        return (pb, pbtxt)
    if model_name == "hog":
        return ()
    raise ValueError(f"Nieznany model: {model_name}")


# ---------- detektory: detect(zdjęcie) -> (ramki xywh, pewności) ----------


class YoloxDetector:
    INPUT = 640

    def __init__(self, onnx_path, conf):
        self.net = cv2.dnn.readNetFromONNX(onnx_path)
        self.conf = conf
        grids, strides = [], []
        for stride in (8, 16, 32):
            n = self.INPUT // stride
            xs, ys = np.meshgrid(np.arange(n), np.arange(n))
            grids.append(np.stack((xs, ys), 2).reshape(-1, 2))
            strides.append(np.full((n * n, 1), stride))
        self.grid = np.concatenate(grids)
        self.stride = np.concatenate(strides)

    def detect(self, image):
        h, w = image.shape[:2]
        ratio = min(self.INPUT / h, self.INPUT / w)
        resized = cv2.resize(image, (int(w * ratio), int(h * ratio)))
        canvas = np.full((self.INPUT, self.INPUT, 3), 114, np.uint8)
        canvas[: resized.shape[0], : resized.shape[1]] = resized

        blob = canvas.transpose(2, 0, 1)[None].astype(np.float32)
        self.net.setInput(blob)
        out = self.net.forward()[0]

        centers = (out[:, :2] + self.grid) * self.stride
        sizes = np.exp(out[:, 2:4]) * self.stride
        scores = out[:, 4] * out[:, 5]  # pewność obiektu * klasa "person"
        keep = scores > self.conf
        centers, sizes, scores = centers[keep], sizes[keep], scores[keep]
        boxes = np.concatenate([centers - sizes / 2, sizes], axis=1) / ratio
        return boxes, scores


class TensorflowDetector:
    """Modele z TensorFlow Object Detection API uruchamiane w OpenCV."""

    def __init__(self, pb_path, pbtxt_path, size, conf):
        self.net = cv2.dnn.readNetFromTensorflow(pb_path, pbtxt_path)
        self.size = size
        self.conf = conf

    def detect(self, image):
        h, w = image.shape[:2]
        blob = cv2.dnn.blobFromImage(
            image, size=self.size, swapRB=True, crop=False
        )
        self.net.setInput(blob)
        detections = self.net.forward().reshape(-1, 7)

        boxes, scores = [], []
        for _, class_id, score, x1, y1, x2, y2 in detections:
            if int(class_id) != PERSON_ID or score < self.conf:
                continue
            if max(x1, y1, x2, y2) <= 2:  # współrzędne względne (0-1)
                x1, x2, y1, y2 = x1 * w, x2 * w, y1 * h, y2 * h
            boxes.append([x1, y1, x2 - x1, y2 - y1])
            scores.append(float(score))
        return (
            np.array(boxes, dtype=float).reshape(-1, 4),
            np.array(scores, dtype=float),
        )


class HogDetector:
    def __init__(self, conf):
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    def detect(self, image):
        rects, weights = self.hog.detectMultiScale(
            image, winStride=(8, 8), padding=(8, 8), scale=1.05
        )
        scores = np.array(weights, dtype=float).flatten()
        boxes = np.array(rects, dtype=float).reshape(-1, 4)
        keep = scores > 0.5
        return boxes[keep], scores[keep]


@lru_cache(maxsize=None)
def get_detector(model_name=MODEL_NAME):
    paths = prepare(model_name)
    if model_name in ("yolox_s", "yolox_m"):
        return YoloxDetector(paths[0], CONF)
    if model_name in TF_MODELS:
        _, size = TF_MODELS[model_name]
        return TensorflowDetector(paths[0], paths[1], size, CONF)
    return HogDetector(CONF)


# ---------- kafelkowanie, NMS i rysowanie ----------


def tile_rectangles(height, width, tiles, overlap=0.2):
    tile_h = int(height / tiles * (1 + overlap))
    tile_w = int(width / tiles * (1 + overlap))
    ys = np.linspace(0, height - tile_h, tiles).astype(int)
    xs = np.linspace(0, width - tile_w, tiles).astype(int)
    return [(int(x), int(y), tile_w, tile_h) for y in ys for x in xs]


def detect_boxes(detector, image, tiles):
    """Wykrywa osoby na całym zdjęciu i (opcjonalnie) na kafelkach.

    Z kafelków odrzucamy ramki dotykające ich wewnętrznych krawędzi
    (to ucięte osoby), bo całe osoby łapie przebieg po całym zdjęciu.
    """
    height, width = image.shape[:2]
    all_boxes, all_scores = [], []

    boxes, scores = detector.detect(image)
    all_boxes.append(boxes)
    all_scores.append(scores)

    if tiles > 1 and not isinstance(detector, HogDetector):
        for x, y, tile_w, tile_h in tile_rectangles(height, width, tiles):
            x_end, y_end = x + tile_w, y + tile_h
            tile = image[y:y_end, x:x_end]
            boxes, scores = detector.detect(tile)
            margin = max(3, 0.01 * max(tile_w, tile_h))
            keep = np.ones(len(boxes), dtype=bool)
            if x > 0:
                keep &= boxes[:, 0] > margin
            if x + tile_w < width:
                keep &= boxes[:, 0] + boxes[:, 2] < tile_w - margin
            if y > 0:
                keep &= boxes[:, 1] > margin
            if y + tile_h < height:
                keep &= boxes[:, 1] + boxes[:, 3] < tile_h - margin
            boxes, scores = boxes[keep].copy(), scores[keep]
            boxes[:, 0] += x
            boxes[:, 1] += y
            all_boxes.append(boxes)
            all_scores.append(scores)

    boxes = np.concatenate(all_boxes)
    scores = np.concatenate(all_scores)
    if len(boxes) == 0:
        return []
    kept = cv2.dnn.NMSBoxes(
        boxes.tolist(), scores.tolist(), 0.0, NMS_THRESHOLD
    )
    return [[int(v) for v in boxes[i]] for i in np.array(kept).flatten()]


def detect_people(image):
    """Zwraca (liczba_osób, zdjęcie_z_prostokątami)."""
    height, width = image.shape[:2]
    if max(height, width) > MAX_SIDE:
        scale = MAX_SIDE / max(height, width)
        image = cv2.resize(image, None, fx=scale, fy=scale)

    boxes = detect_boxes(get_detector(), image, TILES)

    thickness = max(2, image.shape[1] // 600)
    for x, y, w, h in boxes:
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), thickness)
    cv2.putText(
        image,
        f"Osoby: {len(boxes)}",
        (10, 20 + 25 * thickness),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5 * thickness,
        (0, 0, 255),
        thickness,
    )
    return len(boxes), image
