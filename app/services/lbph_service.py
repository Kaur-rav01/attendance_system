"""lbph_service.py — LBPH face recognizer."""

import cv2
import numpy as np
import pickle
from typing import Optional

from app.core.config import get_settings
from app.utils.encryption import encrypt_bytes, decrypt_bytes

settings = get_settings()


def _make_recognizer():
    return cv2.face.LBPHFaceRecognizer_create(
        radius=settings.lbph_radius,
        neighbors=settings.lbph_neighbors,
        grid_x=settings.lbph_grid_x,
        grid_y=settings.lbph_grid_y,
    )


class LBPHService:
    def __init__(self):
        self._recognizer = None
        self._label_to_student: dict[int, str] = {}
        self._student_to_label: dict[str, int] = {}
        self._is_trained: bool = False

    def compute_histogram(self, face_gray: np.ndarray) -> bytes:
        tmp = _make_recognizer()
        tmp.train([face_gray], np.array([0]))
        histograms = tmp.getHistograms()
        hist_bytes = pickle.dumps(histograms[0])
        return encrypt_bytes(hist_bytes)

    def decrypt_histogram(self, encrypted_blob: bytes) -> np.ndarray:
        raw = decrypt_bytes(encrypted_blob)
        return pickle.loads(raw)

    def train(self, samples: list) -> None:
        if not samples:
            self._is_trained = False
            return
        faces, labels, student_ids = zip(*samples)
        self._recognizer = _make_recognizer()
        self._recognizer.train(list(faces), np.array(labels, dtype=np.int32))
        self._label_to_student = {int(label): sid for label, sid in zip(labels, student_ids)}
        self._student_to_label = {sid: int(label) for sid, label in zip(student_ids, labels)}
        self._is_trained = True

    def update(self, face_gray: np.ndarray, label: int, student_id: str) -> None:
        if not self._is_trained or self._recognizer is None:
            self.train([(face_gray, label, student_id)])
            return
        self._recognizer.update([face_gray], np.array([label], dtype=np.int32))
        self._label_to_student[label] = student_id
        self._student_to_label[student_id] = label

    def predict(self, face_gray: np.ndarray) -> Optional[dict]:
        if not self._is_trained or self._recognizer is None:
            return None
        label, confidence = self._recognizer.predict(face_gray)
        student_id = self._label_to_student.get(int(label))
        return {
            "student_id": student_id,
            "label": int(label),
            "confidence": float(confidence),
            "passed": confidence < settings.lbph_confidence_threshold,
        }

    @property
    def is_trained(self) -> bool:
        return self._is_trained

    @property
    def num_students(self) -> int:
        return len(self._label_to_student)


_lbph_service: Optional[LBPHService] = None


def get_lbph_service() -> LBPHService:
    global _lbph_service
    if _lbph_service is None:
        _lbph_service = LBPHService()
    return _lbph_service
