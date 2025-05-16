import base64
import cv2
import numpy as np


def file_2_cv2(image_path: str) -> np.ndarray:
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not load image: {image_path}")
    return img


def base64_2_cv2(b64img: str) -> np.ndarray:
    imgstr = base64.b64decode(b64img)
    imgarray = np.frombuffer(imgstr, np.uint8)
    img = cv2.imdecode(imgarray, cv2.IMREAD_COLOR)
    return img
