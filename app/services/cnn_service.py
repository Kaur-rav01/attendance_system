# """cnn_service.py — CNN face embedding using InsightFace ArcFace."""

# import numpy as np
# from typing import Optional

# from app.core.config import get_settings
# from app.utils.encryption import encrypt_float_array, decrypt_float_array

# settings = get_settings()

# CNN_VECTOR_DIM = 512


# class CNNService:
#     def __init__(self):
#         self._app = None

#     def _load(self):
#         if self._app is not None:
#             return
#         try:
#             from insightface.app import FaceAnalysis
#             self._app = FaceAnalysis(
#                 name=settings.cnn_model_name,
#                 providers=["CPUExecutionProvider"],
#             )
#             self._app.prepare(ctx_id=-1, det_size=(640, 640))
#         except ImportError:
#             raise RuntimeError("InsightFace not installed: pip install insightface onnxruntime")

#     def embed(self, face_rgb: np.ndarray) -> Optional[np.ndarray]:
#         """Return 512-d L2-normalized ArcFace embedding, or None."""
#         self._load()
#         faces = self._app.get(face_rgb)
#         if not faces:
#             return None
#         face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
#         return face.normed_embedding.astype(np.float32)

#     def embed_and_encrypt(self, face_rgb: np.ndarray) -> Optional[bytes]:
#         emb = self.embed(face_rgb)
#         return encrypt_float_array(emb) if emb is not None else None

#     @staticmethod
#     def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
#         return float(np.dot(a, b))

#     def is_match(self, sim: float) -> bool:
#         return sim >= settings.cnn_similarity_threshold

#     def compare_encrypted(self, blob: bytes, query: np.ndarray) -> float:
#         stored = decrypt_float_array(blob, CNN_VECTOR_DIM)
#         return self.cosine_similarity(stored, query)


# _cnn: Optional[CNNService] = None


# def get_cnn_service() -> CNNService:
#     global _cnn
#     if _cnn is None:
#         _cnn = CNNService()
#     return _cnn
# """cnn_service.py — LBPH-only mode."""
# import numpy as np
# from typing import Optional

# CNN_VECTOR_DIM = 512

# class CNNService:
#     def embed(self, face_rgb: np.ndarray) -> Optional[np.ndarray]:
#         return None

#     def is_match(self, sim: float) -> bool:
#         return False

#     @staticmethod
#     def cosine_similarity(a, b) -> float:
#         return 0.0

#     def compare_encrypted(self, blob, query) -> float:
#         return 0.0

#     @staticmethod
#     def to_pgvector_list(embedding) -> list:
#         return [0.0] * CNN_VECTOR_DIM

# _cnn = None
# def get_cnn_service() -> CNNService:
#     global _cnn
#     if _cnn is None:
#         _cnn = CNNService()
#     return _cnn

# cnn_service.py — ArcFace embeddings using DeepFace
# import numpy as np
# from typing import Optional
# from deepface import DeepFace

# CNN_VECTOR_DIM = 512

# class CNNService:
#     def __init__(self):
#         pass

#     def embed(self, face_rgb: np.ndarray) -> Optional[np.ndarray]:
#         """
#         Return 512-d L2-normalized ArcFace embedding using DeepFace.
#         Input: RGB or BGR image (DeepFace handles both).
#         """
#         try:
#             result = DeepFace.represent(
#                 face_rgb,
#                 model_name="ArcFace",
#                 enforce_detection=False
#             )
#             if not result:
#                 return None
#             emb = np.array(result[0]["embedding"], dtype=np.float32)
#             # Normalize to unit length
#             norm = np.linalg.norm(emb)
#             return emb / norm if norm > 0 else emb
#         except Exception as e:
#             print(f"DeepFace embedding error: {e}")
#             return None

#     @staticmethod
#     def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
#         """Cosine similarity between two embeddings."""
#         return float(np.dot(a, b))

#     def is_match(self, sim: float, threshold: float = 0.65) -> bool:
#         """Check if similarity passes threshold."""
#         return sim >= threshold


# # ── Singleton ─────────────────────────────────────────────
# _cnn: Optional[CNNService] = None

# def get_cnn_service() -> CNNService:
#     global _cnn
#     if _cnn is None:
#         _cnn = CNNService()
#     return _cnn
# cnn_service.py — ArcFace embeddings using DeepFace
# import numpy as np
# from typing import Optional
# from deepface import DeepFace

# CNN_VECTOR_DIM = 512

# class CNNService:
#     def __init__(self):
#         pass

#     def embed(self, face_rgb: np.ndarray) -> Optional[np.ndarray]:
#         """
#         Return 512-d L2-normalized ArcFace embedding using DeepFace.
#         Input: RGB or BGR image (DeepFace handles both).
#         """
#         try:
#             # DeepFace.represent returns a list of dicts
#             result = DeepFace.represent(
#                 img_path=face_rgb,       # can be numpy array
#                 model_name="ArcFace",
#                 enforce_detection=False
#             )

#             # Defensive check: make sure we got a list with an embedding
#             if isinstance(result, list) and len(result) > 0 and "embedding" in result[0]:
#                 emb = np.array(result[0]["embedding"], dtype=np.float32)
#                 # Normalize to unit length
#                 norm = np.linalg.norm(emb)
#                 return emb / norm if norm > 0 else emb
#             else:
#                 print("DeepFace returned unexpected format:", result)
#                 return None

#         except Exception as e:
#             print(f"DeepFace embedding error: {e}")
#             return None

#     @staticmethod
#     def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
#         """Cosine similarity between two embeddings."""
#         return float(np.dot(a, b))

#     def is_match(self, sim: float, threshold: float = 0.65) -> bool:
#         """Check if similarity passes threshold."""
#         return sim >= threshold


# # ── Singleton ─────────────────────────────────────────────
# _cnn: Optional[CNNService] = None

# def get_cnn_service() -> CNNService:
#     global _cnn
#     if _cnn is None:
#         _cnn = CNNService()
#     return _cnn
# cnn_service.py — ArcFace embeddings using DeepFace
# import numpy as np
# from typing import Optional, Union
# from deepface import DeepFace

# CNN_VECTOR_DIM = 512

# class CNNService:
#     def __init__(self):
#         pass

#     def embed(self, face_rgb: Union[np.ndarray, str]) -> Optional[np.ndarray]:
#         """
#         Return 512-d L2-normalized ArcFace embedding using DeepFace.
#         Accepts numpy array or image path.
#         """
#         try:
#             result = DeepFace.represent(
#                 img_path=face_rgb,
#                 model_name="ArcFace",
#                 enforce_detection=False
#             )

#             # Case 1: DeepFace returns a list of dicts
#             if isinstance(result, list) and len(result) > 0 and "embedding" in result[0]:
#                 emb = np.array(result[0]["embedding"], dtype=np.float32)

#             # Case 2: DeepFace returns a dict directly
#             elif isinstance(result, dict) and "embedding" in result:
#                 emb = np.array(result["embedding"], dtype=np.float32)

#             else:
#                 print("DeepFace returned unexpected format:", result)
#                 return None

#             # Normalize to unit length
#             norm = np.linalg.norm(emb)
#             return emb / norm if norm > 0 else emb

#         except Exception as e:
#             print(f"DeepFace embedding error: {e}")
#             return None

#     @staticmethod
#     def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
#         """Cosine similarity between two embeddings."""
#         return float(np.dot(a, b))

#     def is_match(self, sim: float, threshold: float = 0.65) -> bool:
#         """Check if similarity passes threshold."""
#         return sim >= threshold


# # ── Singleton ─────────────────────────────────────────────
# _cnn: Optional[CNNService] = None

# def get_cnn_service() -> CNNService:
#     global _cnn
#     if _cnn is None:
#         _cnn = CNNService()
#     return _cnn

# # cnn_service.py — ArcFace embeddings using DeepFace
# import numpy as np
# from typing import Optional, Union
# from deepface import DeepFace
# import cv2

# CNN_VECTOR_DIM = 512

# class CNNService:
#     def __init__(self):
#         pass

#     def embed(self, face_img: Union[np.ndarray, str]) -> Optional[np.ndarray]:
#         """
#         Return 512-d L2-normalized ArcFace embedding using DeepFace.
#         Accepts numpy array (grayscale or RGB) or image path.
#         """
#         try:
#             # If grayscale, convert to RGB
#             if isinstance(face_img, np.ndarray) and len(face_img.shape) == 2:
#                 face_img = cv2.cvtColor(face_img, cv2.COLOR_GRAY2RGB)

#             result = DeepFace.represent(
#                 img_path=face_img,
#                 model_name="ArcFace",
#                 enforce_detection=False
#             )

#             # Handle both list-of-dicts and dict return formats
#             if isinstance(result, list) and len(result) > 0 and "embedding" in result[0]:
#                 emb = np.array(result[0]["embedding"], dtype=np.float32)
#             elif isinstance(result, dict) and "embedding" in result:
#                 emb = np.array(result["embedding"], dtype=np.float32)
#             else:
#                 print("DeepFace returned unexpected format:", result)
#                 return None

#             # Normalize to unit length
#             norm = np.linalg.norm(emb)
#             return emb / norm if norm > 0 else emb

#         except Exception as e:
#             print(f"DeepFace embedding error: {e}")
#             return None

#     @staticmethod
#     def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
#         """Cosine similarity between two embeddings."""
#         return float(np.dot(a, b))

#     def is_match(self, sim: float, threshold: float = 0.65) -> bool:
#         """Check if similarity passes threshold."""
#         return sim >= threshold


# # ── Singleton ─────────────────────────────────────────────
# _cnn: Optional[CNNService] = None

# def get_cnn_service() -> CNNService:
#     global _cnn
#     if _cnn is None:
#         _cnn = CNNService()
#     return _cnn


# cnn_service.py — ArcFace embeddings using DeepFace
import numpy as np
from typing import Optional, Union
from deepface import DeepFace
import cv2

CNN_VECTOR_DIM = 512

class CNNService:
    def __init__(self):
        pass

    def embed(self, face_img: Union[np.ndarray, str]) -> Optional[np.ndarray]:
        """
        Return 512-d L2-normalized ArcFace embedding using DeepFace.
        Accepts numpy array (grayscale or RGB) or image path.
        """
        try:
            # If grayscale, convert to RGB
            if isinstance(face_img, np.ndarray) and len(face_img.shape) == 2:
                face_img = cv2.cvtColor(face_img, cv2.COLOR_GRAY2RGB)

            result = DeepFace.represent(
                img_path=face_img,
                model_name="ArcFace",
                enforce_detection=False
            )

            # Handle both list-of-dicts and dict return formats
            if isinstance(result, list) and len(result) > 0 and "embedding" in result[0]:
                emb = np.array(result[0]["embedding"], dtype=np.float32)
            elif isinstance(result, dict) and "embedding" in result:
                emb = np.array(result["embedding"], dtype=np.float32)
            else:
                print("DeepFace returned unexpected format:", result)
                return None

            # Normalize to unit length
            norm = np.linalg.norm(emb)
            return emb / norm if norm > 0 else emb

        except Exception as e:
            print(f"DeepFace embedding error: {e}")
            return None

    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Cosine similarity between two embeddings."""
        return float(np.dot(a, b))

    def is_match(self, sim: float, threshold: float = 0.65) -> bool:
        """Check if similarity passes threshold."""
        return sim >= threshold


# ── Singleton ─────────────────────────────────────────────
_cnn: Optional[CNNService] = None

def get_cnn_service() -> CNNService:
    global _cnn
    if _cnn is None:
        _cnn = CNNService()
    return _cnn
