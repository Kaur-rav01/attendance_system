"""image_utils.py — Face detection and preprocessing for enrollment and recognition."""

import cv2
import numpy as np
from pathlib import Path
from typing import Optional


# Haar cascade for fast face detection
_face_cascade = None


def _get_cascade():
    global _face_cascade
    if _face_cascade is None:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _face_cascade = cv2.CascadeClassifier(cascade_path)
    return _face_cascade


def detect_face(image_bgr: np.ndarray) -> Optional[np.ndarray]:
    """Detect largest face in image, return cropped grayscale 200x200."""
    cascade = _get_cascade()
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60),
        flags=cv2.CASCADE_SCALE_IMAGE,
    )

    if len(faces) == 0:
        return None

    # Pick largest face
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])

    # Add 20% padding
    pad = int(0.2 * min(w, h))
    x1 = max(0, x - pad)
    y1 = max(0, y - pad)
    x2 = min(image_bgr.shape[1], x + w + pad)
    y2 = min(image_bgr.shape[0], y + h + pad)

    face_gray = gray[y1:y2, x1:x2]
    face_resized = cv2.resize(face_gray, (200, 200))
    return face_resized


def extract_face_for_enrollment(image_path: str) -> Optional[dict]:
    """
    Load image from path, detect face, return both LBPH and CNN inputs.
    Returns None if no face detected.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    # LBPH input: grayscale 200x200
    lbph_face = detect_face(img)
    if lbph_face is None:
        return None

    # CNN input: RGB 112x112
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    cnn_face = cv2.resize(rgb, (112, 112))

    return {
        "lbph_input": lbph_face,
        "cnn_input": cnn_face,
    }


def extract_face_from_frame(frame_bgr: np.ndarray) -> Optional[dict]:
    """
    Extract face from a live camera frame.
    Returns dict with lbph_input, cnn_input, and bbox, or None.
    """
    cascade = _get_cascade()
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    gray_eq = cv2.equalizeHist(gray)

    faces = cascade.detectMultiScale(
        gray_eq,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60),
    )

    if len(faces) == 0:
        return None

    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])

    # LBPH
    face_gray = gray[y:y+h, x:x+w]
    lbph_face = cv2.resize(face_gray, (200, 200))

    # CNN
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    cnn_face = cv2.resize(rgb[y:y+h, x:x+w], (112, 112))

    return {
        "lbph_input": lbph_face,
        "cnn_input": cnn_face,
        "bbox": (x, y, w, h),
    }


def frame_to_jpeg_bytes(frame_bgr: np.ndarray) -> bytes:
    """Convert BGR frame to JPEG bytes for streaming."""
    _, buf = cv2.imencode(".jpg", frame_bgr)
    return buf.tobytes()
