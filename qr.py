import cv2
import numpy as np


def read_qr(file_bytes):
    data = np.frombuffer(file_bytes, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        return None

    detector = cv2.QRCodeDetector()
    text, points, _ = detector.detectAndDecode(image)
    if text == "":
        return None
    return text