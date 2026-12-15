"""Wykrywanie osób na zdjęciu.

Używamy klasycznego, dobrze znanego algorytmu HOG + SVM (Dalal & Triggs, 2005),
który jest wbudowany w OpenCV jako gotowy detektor pieszych
(cv2.HOGDescriptor_getDefaultPeopleDetector).
Nie trzeba pobierać żadnego modelu.
"""

import cv2

MAX_WIDTH = 800  # mniejsze zdjęcie = szybsza analiza

hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def detect_people(image):
    """Zwraca (liczba_osób, zdjęcie_z_prostokątami)."""
    # 1. Zmniejszenie zdjęcia (jeśli jest duże)
    if image.shape[1] > MAX_WIDTH:
        scale = MAX_WIDTH / image.shape[1]
        image = cv2.resize(image, None, fx=scale, fy=scale)

    # 2. Detekcja HOG
    rects, weights = hog.detectMultiScale(
        image, winStride=(8, 8), padding=(8, 8), scale=1.05
    )

    # 3. Non-Maximum Suppression – usuwa nakładające się prostokąty
    #    tej samej osoby
    boxes = [list(map(int, r)) for r in rects]
    scores = [float(w) for w in weights.flatten()] if len(weights) else []
    keep = cv2.dnn.NMSBoxes(
        boxes, scores, score_threshold=0.5, nms_threshold=0.4
    )
    keep = [int(i) for i in (keep.flatten() if len(keep) else [])]

    # 4. Rysowanie prostokątów
    for i in keep:
        x, y, w, h = boxes[i]
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.putText(
        image,
        f"Osoby: {len(keep)}",
        (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 0, 255),
        2,
    )

    return len(keep), image
