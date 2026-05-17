# # """recognition.py — Hybrid LBPH + CNN face recognition for attendance."""

# # import pickle
# # import numpy as np
# # from typing import Optional
# # from sqlalchemy import text
# # from sqlalchemy.ext.asyncio import AsyncSession

# # from app.services.lbph_service import get_lbph_service, LBPHService
# # from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
# # from app.utils.image_utils import extract_face_from_frame
# # from app.utils.encryption import decrypt_bytes, decrypt_float_array
# # from app.core.config import get_settings

# # settings = get_settings()


# # class RecognitionService:
# #     """
# #     Two-stage recognition:
# #     1. LBPH fast shortlist (top-N candidates)
# #     2. CNN cosine similarity for final verification
# #     """

# #     def __init__(self):
# #         self.lbph = get_lbph_service()
# #         self.cnn = get_cnn_service()

# #     async def load_models(self, db: AsyncSession, institution_id: str):
# #         """Load all enrolled face data into memory for recognition."""
# #         rows = (await db.execute(
# #             text("""
# #                 SELECT fv.student_id, fv.lbph_histogram, fv.lbph_label,
# #                        fv.cnn_vector, s.full_name
# #                 FROM face_vectors fv
# #                 JOIN students s ON s.id = fv.student_id
# #                 WHERE fv.institution_id = :iid
# #             """),
# #             {"iid": institution_id},
# #         )).fetchall()

# #         if not rows:
# #             return False

# #         # Store CNN vectors in memory for fast lookup
# #         self._cnn_store = {}  # student_id -> np.ndarray
# #         for row in rows:
# #             try:
# #                 # CNN vector stored as pgvector string "[0.1, 0.2, ...]"
# #                 vec_str = row[3]
# #                 if vec_str and vec_str != str([0.0] * CNN_VECTOR_DIM):
# #                     vals = [float(x) for x in vec_str.strip("[]").split(",")]
# #                     self._cnn_store[str(row[0])] = np.array(vals, dtype=np.float32)
# #             except Exception:
# #                 pass

# #         self._label_to_info = {
# #             int(row[2]): {"student_id": str(row[0]), "name": row[4]}
# #             for row in rows
# #         }

# #         return True

# #     async def recognize_frame(
# #         self,
# #         db: AsyncSession,
# #         institution_id: str,
# #         frame_bgr: np.ndarray,
# #     ) -> Optional[dict]:
# #         """
# #         Recognize a face in a camera frame.
# #         Returns recognition result dict or None if no face/no match.
# #         """
# #         face_data = extract_face_from_frame(frame_bgr)
# #         if face_data is None:
# #             return None

# #         # Load models if not loaded
# #         if not hasattr(self, "_cnn_store"):
# #             loaded = await self.load_models(db, institution_id)
# #             if not loaded:
# #                 return None

# #         # Stage 1: LBPH prediction
# #         lbph_result = self.lbph.predict(face_data["lbph_input"])

# #         # Stage 2: CNN verification
# #         cnn_embedding = self.cnn.embed(face_data["cnn_input"])

# #         best_match = None
# #         best_sim = -1.0

# #         if cnn_embedding is not None and hasattr(self, "_cnn_store"):
# #             for student_id, stored_vec in self._cnn_store.items():
# #                 sim = float(np.dot(cnn_embedding, stored_vec))
# #                 if sim > best_sim:
# #                     best_sim = sim
# #                     best_match = student_id

# #         # Decision: both LBPH and CNN must agree (or CNN alone if LBPH not trained)
# #         student_id = None
# #         confidence = 0.0
# #         method = "none"

# #         if best_match and best_sim >= settings.cnn_similarity_threshold:
# #             if lbph_result and lbph_result["passed"] and lbph_result["student_id"] == best_match:
# #                 confidence = best_sim * 100
# #                 method = "hybrid"
# #             elif lbph_result is None or not self.lbph.is_trained:
# #                 confidence = best_sim * 100
# #                 method = "cnn_only"
# #             else:
# #                 # CNN confident but LBPH disagrees — trust CNN if very confident
# #                 if best_sim >= 0.7:
# #                     confidence = best_sim * 100
# #                     method = "cnn_override"
# #                 else:
# #                     return {
# #                         "recognized": False,
# #                         "reason": "lbph_cnn_disagreement",
# #                         "bbox": face_data["bbox"],
# #                     }
# #             student_id = best_match

# #         elif lbph_result and lbph_result["passed"] and not self._cnn_store:
# #             student_id = lbph_result["student_id"]
# #             confidence = (1 - lbph_result["confidence"] / 100) * 100
# #             method = "lbph_only"

# #         if not student_id:
# #             return {
# #                 "recognized": False,
# #                 "reason": "no_match",
# #                 "bbox": face_data.get("bbox"),
# #             }

# #         info = self._label_to_info.get(
# #             next((k for k, v in self._label_to_info.items() if v["student_id"] == student_id), None),
# #             {}
# #         )

# #         return {
# #             "recognized": True,
# #             "student_id": student_id,
# #             "name": info.get("name", "Unknown"),
# #             "confidence": round(confidence, 2),
# #             "method": method,
# #             "bbox": face_data.get("bbox"),
# #         }

# #     def invalidate_cache(self):
# #         """Call after enrollment to force model reload."""
# #         if hasattr(self, "_cnn_store"):
# #             del self._cnn_store
# #         if hasattr(self, "_label_to_info"):
# #             del self._label_to_info


# # _recognition_service: Optional[RecognitionService] = None


# # def get_recognition_service() -> RecognitionService:
# #     global _recognition_service
# #     if _recognition_service is None:
# #         _recognition_service = RecognitionService()
# #     return _recognition_service
# # """recognition.py — Hybrid LBPH + CNN face recognition for attendance."""

# # import logging
# # import traceback
# # from typing import Optional

# # import numpy as np
# # from sqlalchemy import text
# # from sqlalchemy.ext.asyncio import AsyncSession

# # from app.services.lbph_service import get_lbph_service
# # from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
# # from app.utils.image_utils import extract_face_from_frame
# # from app.core.config import get_settings

# # settings = get_settings()
# # logger = logging.getLogger(__name__)


# # class RecognitionService:
# #     """
# #     Two-stage recognition:
# #     1. LBPH fast shortlist (top-N candidates)
# #     2. CNN cosine similarity for final verification
# #     """

# #     def __init__(self):
# #         self.lbph = get_lbph_service()
# #         self.cnn = get_cnn_service()
# #         self._cnn_store: dict = {}        # student_id -> np.ndarray
# #         self._label_to_info: dict = {}    # lbph_label (int) -> {student_id, name}
# #         self._loaded: bool = False        # whether load_models has succeeded

# #     async def load_models(self, db: AsyncSession, institution_id: str) -> bool:
# #         """
# #         Load all enrolled face data into memory for recognition.
# #         Returns True if at least one student is loaded, False otherwise.
# #         Resets internal state on each call so stale data is never used.
# #         """
# #         # Always reset so a failed load doesn't leave partial data
# #         self._cnn_store = {}
# #         self._label_to_info = {}
# #         self._loaded = False

# #         try:
# #             rows = (await db.execute(
# #                 text("""
# #                     SELECT fv.student_id,
# #                            fv.lbph_histogram,
# #                            fv.lbph_label,
# #                            fv.cnn_vector,
# #                            s.full_name
# #                     FROM face_vectors fv
# #                     JOIN students s ON s.id = fv.student_id
# #                     WHERE fv.institution_id = :iid
# #                       AND s.is_enrolled = TRUE
# #                       AND s.consent_given = TRUE
# #                 """),
# #                 {"iid": institution_id},
# #             )).fetchall()
# #         except Exception as e:
# #             logger.error(f"DB error in load_models: {e}\n{traceback.format_exc()}")
# #             raise  # Re-raise so the caller (WebSocket) can report it

# #         if not rows:
# #             logger.warning(f"No enrolled face vectors found for institution {institution_id}")
# #             return False

# #         empty_cnn = str([0.0] * CNN_VECTOR_DIM)

# #         for row in rows:
# #             student_id = str(row[0])
# #             lbph_label = int(row[2])
# #             cnn_vector_str = row[3]
# #             full_name = row[4]

# #             # ── CNN vector ────────────────────────────────────────────────
# #             if cnn_vector_str and cnn_vector_str.strip() != empty_cnn:
# #                 try:
# #                     vals = [float(x) for x in cnn_vector_str.strip("[]").split(",")]
# #                     if len(vals) == CNN_VECTOR_DIM:
# #                         vec = np.array(vals, dtype=np.float32)
# #                         # Normalise so dot product == cosine similarity
# #                         norm = np.linalg.norm(vec)
# #                         if norm > 0:
# #                             vec = vec / norm
# #                         self._cnn_store[student_id] = vec
# #                     else:
# #                         logger.warning(
# #                             f"Student {student_id} CNN vector has wrong dim "
# #                             f"({len(vals)} vs {CNN_VECTOR_DIM}) — skipping CNN for this student"
# #                         )
# #                 except Exception as e:
# #                     logger.warning(f"Failed to parse CNN vector for {student_id}: {e}")

# #             # ── LBPH label map ────────────────────────────────────────────
# #             self._label_to_info[lbph_label] = {
# #                 "student_id": student_id,
# #                 "name": full_name,
# #             }

# #         if not self._cnn_store and not self._label_to_info:
# #             logger.warning("No usable face vectors loaded (all malformed?)")
# #             return False

# #         self._loaded = True
# #         logger.info(
# #             f"Loaded {len(self._cnn_store)} CNN vectors and "
# #             f"{len(self._label_to_info)} LBPH labels for institution {institution_id}"
# #         )
# #         return True

# #     async def recognize_frame(
# #         self,
# #         db: AsyncSession,
# #         institution_id: str,
# #         frame_bgr: np.ndarray,
# #     ) -> Optional[dict]:
# #         """
# #         Recognize a face in a camera frame.
# #         Returns a result dict or None if no face detected.
# #         """
# #         # ── Extract face ──────────────────────────────────────────────────
# #         face_data = extract_face_from_frame(frame_bgr)
# #         if face_data is None:
# #             return None  # No face visible — normal, not an error

# #         # ── Lazy-load models if needed ────────────────────────────────────
# #         if not self._loaded:
# #             try:
# #                 loaded = await self.load_models(db, institution_id)
# #                 if not loaded:
# #                     return {"recognized": False, "reason": "no_enrollments", "bbox": face_data.get("bbox")}
# #             except Exception as e:
# #                 logger.error(f"Lazy load_models failed: {e}")
# #                 return {"recognized": False, "reason": "model_load_error", "bbox": face_data.get("bbox")}

# #         # ── Stage 1: LBPH prediction ──────────────────────────────────────
# #         lbph_result = None
# #         try:
# #             if self.lbph.is_trained:
# #                 lbph_result = self.lbph.predict(face_data["lbph_input"])
# #         except Exception as e:
# #             logger.warning(f"LBPH predict error (non-fatal): {e}")

# #         # ── Stage 2: CNN cosine similarity ────────────────────────────────
# #         cnn_embedding = None
# #         best_match: Optional[str] = None
# #         best_sim = -1.0

# #         try:
# #             cnn_embedding = self.cnn.embed(face_data["cnn_input"])
# #         except Exception as e:
# #             logger.warning(f"CNN embed error (non-fatal): {e}")

# #         if cnn_embedding is not None and self._cnn_store:
# #             # Normalise query embedding
# #             norm = np.linalg.norm(cnn_embedding)
# #             if norm > 0:
# #                 cnn_embedding = cnn_embedding / norm

# #             for sid, stored_vec in self._cnn_store.items():
# #                 sim = float(np.dot(cnn_embedding, stored_vec))
# #                 if sim > best_sim:
# #                     best_sim = sim
# #                     best_match = sid

# #         # ── Decision logic ────────────────────────────────────────────────
# #         student_id: Optional[str] = None
# #         confidence = 0.0
# #         method = "none"

# #         cnn_threshold = settings.cnn_similarity_threshold

# #         if best_match and best_sim >= cnn_threshold:
# #             lbph_agrees = (
# #                 lbph_result is not None
# #                 and lbph_result.get("passed")
# #                 and lbph_result.get("student_id") == best_match
# #             )

# #             if lbph_agrees:
# #                 confidence = best_sim * 100
# #                 method = "hybrid"
# #                 student_id = best_match

# #             elif not self.lbph.is_trained or lbph_result is None:
# #                 # LBPH not available — trust CNN alone
# #                 confidence = best_sim * 100
# #                 method = "cnn_only"
# #                 student_id = best_match

# #             elif best_sim >= 0.70:
# #                 # CNN very confident, override LBPH disagreement
# #                 confidence = best_sim * 100
# #                 method = "cnn_override"
# #                 student_id = best_match

# #             else:
# #                 return {
# #                     "recognized": False,
# #                     "reason": "lbph_cnn_disagreement",
# #                     "bbox": face_data.get("bbox"),
# #                 }

# #         elif lbph_result and lbph_result.get("passed") and not self._cnn_store:
# #             # No CNN vectors at all — fall back to LBPH only
# #             student_id = lbph_result["student_id"]
# #             confidence = max(0.0, (1 - lbph_result["confidence"] / 100) * 100)
# #             method = "lbph_only"

# #         if not student_id:
# #             return {
# #                 "recognized": False,
# #                 "reason": "no_match",
# #                 "bbox": face_data.get("bbox"),
# #             }

# #         # ── Resolve student info ──────────────────────────────────────────
# #         info: dict = {}
# #         for label_info in self._label_to_info.values():
# #             if label_info["student_id"] == student_id:
# #                 info = label_info
# #                 break

# #         if not info:
# #             logger.warning(f"student_id {student_id} matched but not in label map — stale cache?")
# #             return {"recognized": False, "reason": "stale_cache", "bbox": face_data.get("bbox")}

# #         return {
# #             "recognized": True,
# #             "student_id": student_id,
# #             "name": info.get("name", "Unknown"),
# #             "confidence": round(confidence, 2),
# #             "method": method,
# #             "bbox": face_data.get("bbox"),
# #         }

# #     def invalidate_cache(self):
# #         """Call after enrollment to force model reload on next frame."""
# #         self._cnn_store = {}
# #         self._label_to_info = {}
# #         self._loaded = False
# #         logger.info("Recognition cache invalidated")


# # # ── Singleton ────────────────────────────────────────────────────────────
# # _recognition_service: Optional[RecognitionService] = None


# # def get_recognition_service() -> RecognitionService:
# #     global _recognition_service
# #     if _recognition_service is None:
# #         _recognition_service = RecognitionService()
# """recognition.py — Hybrid LBPH + CNN face recognition for attendance."""

# import logging
# import traceback
# from typing import Optional

# import numpy as np
# from sqlalchemy import text
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.services.lbph_service import get_lbph_service
# from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
# from app.utils.image_utils import extract_face_from_frame
# from app.core.config import get_settings

# settings = get_settings()
# logger = logging.getLogger(__name__)


# class RecognitionService:
#     """
#     Two-stage recognition:
#     1. LBPH fast shortlist (top-N candidates)
#     2. CNN cosine similarity for final verification
#     """

#     def __init__(self):
#         self.lbph = get_lbph_service()
#         self.cnn = get_cnn_service()
#         self._cnn_store: dict = {}        # student_id -> np.ndarray
#         self._label_to_info: dict = {}    # lbph_label (int) -> {student_id, name}
#         self._loaded: bool = False

#     async def load_models(self, db: AsyncSession, institution_id: str) -> bool:
#         """
#         Load all enrolled face data into memory for recognition.
#         Resets internal state on each call so stale data is never used.
#         """
#         self._cnn_store = {}
#         self._label_to_info = {}
#         self._loaded = False

#         try:
#             rows = (await db.execute(
#                 text("""
#                     SELECT fv.student_id,
#                            fv.lbph_histogram,
#                            fv.lbph_label,
#                            fv.cnn_vector,
#                            s.full_name
#                     FROM face_vectors fv
#                     JOIN students s ON s.id = fv.student_id
#                     WHERE fv.institution_id = :iid
#                       AND s.is_enrolled = TRUE
#                       AND s.consent_given = TRUE
#                 """),
#                 {"iid": institution_id},
#             )).fetchall()
#         except Exception as e:
#             logger.error(f"DB error in load_models: {e}\n{traceback.format_exc()}")
#             raise

#         if not rows:
#             logger.warning(f"No enrolled face vectors found for institution {institution_id}")
#             return False

#         logger.info(f"Found {len(rows)} face_vector rows in DB for institution {institution_id}")

#         empty_cnn = str([0.0] * CNN_VECTOR_DIM)

#         for row in rows:
#             student_id = str(row[0])
#             lbph_label = int(row[2])
#             cnn_vector_str = row[3]
#             full_name = row[4]

#             logger.debug(
#                 f"  Student {student_id} ({full_name}): "
#                 f"lbph_label={lbph_label}, "
#                 f"cnn_vector_present={bool(cnn_vector_str and cnn_vector_str.strip() != empty_cnn)}"
#             )

#             # ── CNN vector ────────────────────────────────────────────────
#             if cnn_vector_str and cnn_vector_str.strip() != empty_cnn:
#                 try:
#                     vals = [float(x) for x in cnn_vector_str.strip("[]").split(",")]
#                     if len(vals) == CNN_VECTOR_DIM:
#                         vec = np.array(vals, dtype=np.float32)
#                         norm = np.linalg.norm(vec)
#                         if norm > 0:
#                             vec = vec / norm
#                         self._cnn_store[student_id] = vec
#                         logger.debug(f"    CNN vector loaded OK (dim={len(vals)}, norm={norm:.4f})")
#                     else:
#                         logger.warning(
#                             f"Student {student_id} CNN vector has wrong dim "
#                             f"({len(vals)} vs {CNN_VECTOR_DIM}) — skipping CNN for this student"
#                         )
#                 except Exception as e:
#                     logger.warning(f"Failed to parse CNN vector for {student_id}: {e}")
#             else:
#                 logger.warning(f"Student {student_id} has no CNN vector or it is zeroed out")

#             # ── LBPH label map ────────────────────────────────────────────
#             self._label_to_info[lbph_label] = {
#                 "student_id": student_id,
#                 "name": full_name,
#             }

#         if not self._cnn_store and not self._label_to_info:
#             logger.warning("No usable face vectors loaded (all malformed?)")
#             return False

#         self._loaded = True
#         logger.info(
#             f"✓ Loaded {len(self._cnn_store)} CNN vectors and "
#             f"{len(self._label_to_info)} LBPH labels for institution {institution_id}"
#         )
#         logger.info(f"  CNN threshold: {settings.cnn_similarity_threshold}")
#         logger.info(f"  LBPH trained: {self.lbph.is_trained}")
#         return True

#     async def recognize_frame(
#         self,
#         db: AsyncSession,
#         institution_id: str,
#         frame_bgr: np.ndarray,
#     ) -> Optional[dict]:
#         """
#         Recognize a face in a camera frame.
#         Returns a result dict or None if no face detected.
#         """
#         # ── Extract face ──────────────────────────────────────────────────
#         face_data = extract_face_from_frame(frame_bgr)
#         if face_data is None:
#             logger.debug("No face detected in frame")
#             return None

#         logger.info(f"✓ Face detected — frame shape: {frame_bgr.shape}")

#         # ── Lazy-load models if needed ────────────────────────────────────
#         if not self._loaded:
#             logger.info("Models not loaded yet — lazy loading...")
#             try:
#                 loaded = await self.load_models(db, institution_id)
#                 if not loaded:
#                     logger.warning("load_models returned False — no enrollments")
#                     return {"recognized": False, "reason": "no_enrollments", "bbox": face_data.get("bbox")}
#             except Exception as e:
#                 logger.error(f"Lazy load_models failed: {e}")
#                 return {"recognized": False, "reason": "model_load_error", "bbox": face_data.get("bbox")}

#         # ── Stage 1: LBPH prediction ──────────────────────────────────────
#         lbph_result = None
#         try:
#             if self.lbph.is_trained:
#                 lbph_result = self.lbph.predict(face_data["lbph_input"])
#                 logger.info(f"LBPH result: {lbph_result}")
#             else:
#                 logger.info("LBPH not trained — skipping LBPH stage")
#         except Exception as e:
#             logger.warning(f"LBPH predict error (non-fatal): {e}")

#         # ── Stage 2: CNN cosine similarity ────────────────────────────────
#         cnn_embedding = None
#         best_match: Optional[str] = None
#         best_sim = -1.0

#         try:
#             cnn_embedding = self.cnn.embed(face_data["cnn_input"])
#             if cnn_embedding is not None:
#                 logger.info(f"CNN embedding shape: {cnn_embedding.shape}, dtype: {cnn_embedding.dtype}")
#             else:
#                 logger.warning("CNN embed returned None")
#         except Exception as e:
#             logger.warning(f"CNN embed error (non-fatal): {e}\n{traceback.format_exc()}")

#         if cnn_embedding is not None and self._cnn_store:
#             norm = np.linalg.norm(cnn_embedding)
#             logger.info(f"CNN embedding norm before normalise: {norm:.4f}")
#             if norm > 0:
#                 cnn_embedding = cnn_embedding / norm

#             logger.info(f"Comparing against {len(self._cnn_store)} stored CNN vectors...")
#             for sid, stored_vec in self._cnn_store.items():
#                 sim = float(np.dot(cnn_embedding, stored_vec))
#                 logger.info(f"  Similarity with {sid}: {sim:.4f}")
#                 if sim > best_sim:
#                     best_sim = sim
#                     best_match = sid

#             logger.info(f"Best CNN match: {best_match} (sim={best_sim:.4f}, threshold={settings.cnn_similarity_threshold})")
#         elif not self._cnn_store:
#             logger.warning("CNN store is empty — no enrolled CNN vectors to compare against")
#         elif cnn_embedding is None:
#             logger.warning("CNN embedding is None — skipping CNN comparison")

#         # ── Decision logic ────────────────────────────────────────────────
#         student_id: Optional[str] = None
#         confidence = 0.0
#         method = "none"

#         cnn_threshold = settings.cnn_similarity_threshold

#         if best_match and best_sim >= cnn_threshold:
#             lbph_agrees = (
#                 lbph_result is not None
#                 and lbph_result.get("passed")
#                 and lbph_result.get("student_id") == best_match
#             )
#             logger.info(f"CNN passed threshold. LBPH agrees: {lbph_agrees}")

#             if lbph_agrees:
#                 confidence = best_sim * 100
#                 method = "hybrid"
#                 student_id = best_match

#             elif not self.lbph.is_trained or lbph_result is None:
#                 confidence = best_sim * 100
#                 method = "cnn_only"
#                 student_id = best_match

#             elif best_sim >= 0.70:
#                 confidence = best_sim * 100
#                 method = "cnn_override"
#                 student_id = best_match

#             else:
#                 logger.info(
#                     f"LBPH/CNN disagreement — CNN best={best_match} (sim={best_sim:.4f}), "
#                     f"LBPH best={lbph_result.get('student_id')} (conf={lbph_result.get('confidence'):.2f})"
#                 )
#                 return {
#                     "recognized": False,
#                     "reason": "lbph_cnn_disagreement",
#                     "bbox": face_data.get("bbox"),
#                 }

#         elif lbph_result and lbph_result.get("passed") and not self._cnn_store:
#             logger.info("Falling back to LBPH-only (no CNN store)")
#             student_id = lbph_result["student_id"]
#             confidence = max(0.0, (1 - lbph_result["confidence"] / 100) * 100)
#             method = "lbph_only"

#         else:
#             logger.info(
#                 f"No match — best_sim={best_sim:.4f} below threshold={cnn_threshold}, "
#                 f"lbph_result={lbph_result}"
#             )

#         if not student_id:
#             return {
#                 "recognized": False,
#                 "reason": "no_match",
#                 "bbox": face_data.get("bbox"),
#             }

#         # ── Resolve student info ──────────────────────────────────────────
#         info: dict = {}
#         for label_info in self._label_to_info.values():
#             if label_info["student_id"] == student_id:
#                 info = label_info
#                 break

#         if not info:
#             logger.warning(f"student_id {student_id} matched but not in label map — stale cache?")
#             return {"recognized": False, "reason": "stale_cache", "bbox": face_data.get("bbox")}

#         logger.info(
#             f"✓ Recognized: {info.get('name')} (id={student_id}, "
#             f"confidence={round(confidence,2)}, method={method})"
#         )

#         return {
#             "recognized": True,
#             "student_id": student_id,
#             "name": info.get("name", "Unknown"),
#             "confidence": round(confidence, 2),
#             "method": method,
#             "bbox": face_data.get("bbox"),
#         }

#     def invalidate_cache(self):
#         """Call after enrollment to force model reload on next frame."""
#         self._cnn_store = {}
#         self._label_to_info = {}
#         self._loaded = False
#         logger.info("Recognition cache invalidated")


# # ── Singleton ────────────────────────────────────────────────────────────
# _recognition_service: Optional[RecognitionService] = None


# def get_recognition_service() -> RecognitionService:
#     global _recognition_service
#     if _recognition_service is None:
#         _recognition_service = RecognitionService()
"""recognition.py — Hybrid LBPH + CNN face recognition for attendance."""

import logging
import pickle
import traceback
from typing import Optional

import numpy as np
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.lbph_service import get_lbph_service
from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
from app.utils.image_utils import extract_face_from_frame
from app.utils.encryption import decrypt_bytes
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class RecognitionService:
    """
    Two-stage recognition:
    1. LBPH (retrained from DB on every WebSocket connect)
    2. CNN cosine similarity (when InsightFace is enabled)
    """

    def __init__(self):
        self.lbph = get_lbph_service()
        self.cnn = get_cnn_service()
        self._cnn_store: dict = {}       # student_id -> np.ndarray
        self._label_to_info: dict = {}   # lbph_label (int) -> {student_id, name}
        self._loaded: bool = False

    # ── LBPH reload from DB ───────────────────────────────────────────────

    async def _reload_lbph_from_db(self, db: AsyncSession, institution_id: str):
        """
        Fetch stored face images from DB and retrain the in-memory LBPH
        recognizer. Called every time load_models runs so restarts don't
        break recognition.
        """
        rows = (await db.execute(
            text("""
                SELECT fv.student_id, fv.lbph_label, fv.face_image
                FROM face_vectors fv
                JOIN students s ON s.id = fv.student_id
                WHERE fv.institution_id = :iid
                  AND s.is_enrolled = TRUE
                  AND s.consent_given = TRUE
                  AND fv.face_image IS NOT NULL
            """),
            {"iid": institution_id},
        )).fetchall()

        if not rows:
            logger.warning(
                "No face_image blobs found — LBPH cannot be retrained. "
                "Re-enroll students to store face images."
            )
            return

        samples = []
        for row in rows:
            student_id = str(row[0])
            lbph_label = int(row[1])
            face_blob = row[2]
            try:
                raw = decrypt_bytes(bytes(face_blob))
                face_img = pickle.loads(raw)   # 200x200 uint8 grayscale np.ndarray
                samples.append((face_img, lbph_label, student_id))
            except Exception as e:
                logger.warning(f"Could not decode face image for student {student_id}: {e}")

        if samples:
            self.lbph.train(samples)
            logger.info(f"✓ LBPH retrained with {len(samples)} samples")
        else:
            logger.warning("All face image blobs failed to decode — LBPH not trained")

    # ── Load all models ───────────────────────────────────────────────────

    async def load_models(self, db: AsyncSession, institution_id: str) -> bool:
        """
        Load all enrolled face data into memory for recognition.
        Resets internal state on each call so stale data is never used.
        """
        self._cnn_store = {}
        self._label_to_info = {}
        self._loaded = False

        try:
            rows = (await db.execute(
                text("""
                    SELECT fv.student_id,
                           fv.lbph_label,
                           fv.cnn_vector,
                           s.full_name
                    FROM face_vectors fv
                    JOIN students s ON s.id = fv.student_id
                    WHERE fv.institution_id = :iid
                      AND s.is_enrolled = TRUE
                      AND s.consent_given = TRUE
                """),
                {"iid": institution_id},
            )).fetchall()
        except Exception as e:
            logger.error(f"DB error in load_models: {e}\n{traceback.format_exc()}")
            raise

        if not rows:
            logger.warning(f"No enrolled students found for institution {institution_id}")
            return False

        logger.info(f"Found {len(rows)} enrolled student(s) in DB")

        empty_cnn = str([0.0] * CNN_VECTOR_DIM)

        for row in rows:
            student_id = str(row[0])
            lbph_label = int(row[1])
            cnn_vector_str = row[2]
            full_name = row[3]

            # ── CNN vector ────────────────────────────────────────────────
            if cnn_vector_str and cnn_vector_str.strip() != empty_cnn:
                try:
                    vals = [float(x) for x in cnn_vector_str.strip("[]").split(",")]
                    if len(vals) == CNN_VECTOR_DIM:
                        vec = np.array(vals, dtype=np.float32)
                        norm = np.linalg.norm(vec)
                        if norm > 0:
                            vec = vec / norm
                        self._cnn_store[student_id] = vec
                        logger.info(f"  CNN vector loaded for {full_name} ({student_id})")
                    else:
                        logger.warning(
                            f"Student {student_id} CNN vector wrong dim "
                            f"({len(vals)} vs {CNN_VECTOR_DIM}) — skipping"
                        )
                except Exception as e:
                    logger.warning(f"Failed to parse CNN vector for {student_id}: {e}")
            else:
                logger.warning(
                    f"Student {full_name} has no CNN vector (zeroed) — "
                    "CNN will not work for them"
                )

            # ── LBPH label map ────────────────────────────────────────────
            self._label_to_info[lbph_label] = {
                "student_id": student_id,
                "name": full_name,
            }

        # ── Retrain LBPH from stored face images ──────────────────────────
        try:
            await self._reload_lbph_from_db(db, institution_id)
        except Exception as e:
            logger.error(f"LBPH reload failed (non-fatal): {e}\n{traceback.format_exc()}")

        if not self._cnn_store and not self.lbph.is_trained:
            logger.error(
                "Neither CNN vectors nor LBPH training data available — "
                "recognition will not work. Re-enroll students."
            )
            return False

        self._loaded = True
        logger.info(
            f"✓ Models ready — CNN: {len(self._cnn_store)} vectors, "
            f"LBPH trained: {self.lbph.is_trained} ({self.lbph.num_students} students), "
            f"CNN threshold: {settings.cnn_similarity_threshold}"
        )
        return True

    # ── Recognize a single frame ──────────────────────────────────────────

    async def recognize_frame(
        self,
        db: AsyncSession,
        institution_id: str,
        frame_bgr: np.ndarray,
    ) -> Optional[dict]:
        """
        Recognize a face in a camera frame.
        Returns a result dict or None if no face detected.
        """
        # ── Extract face ──────────────────────────────────────────────────
        face_data = extract_face_from_frame(frame_bgr)
        if face_data is None:
            return None  # No face visible — normal, not an error

        # ── Lazy-load models if needed ────────────────────────────────────
        if not self._loaded:
            logger.info("Models not loaded — lazy loading now...")
            try:
                loaded = await self.load_models(db, institution_id)
                if not loaded:
                    return {
                        "recognized": False,
                        "reason": "no_enrollments",
                        "bbox": face_data.get("bbox"),
                    }
            except Exception as e:
                logger.error(f"Lazy load_models failed: {e}")
                return {
                    "recognized": False,
                    "reason": "model_load_error",
                    "bbox": face_data.get("bbox"),
                }

        # ── Stage 1: LBPH prediction ──────────────────────────────────────
        lbph_result = None
        try:
            if self.lbph.is_trained:
                lbph_result = self.lbph.predict(face_data["lbph_input"])
                logger.info(f"LBPH result: {lbph_result}")
            else:
                logger.info("LBPH not trained — skipping")
        except Exception as e:
            logger.warning(f"LBPH predict error (non-fatal): {e}")

        # ── Stage 2: CNN cosine similarity ────────────────────────────────
        cnn_embedding = None
        best_match: Optional[str] = None
        best_sim = -1.0

        try:
            cnn_embedding = self.cnn.embed(face_data["cnn_input"])
        except Exception as e:
            logger.warning(f"CNN embed error (non-fatal): {e}")

        if cnn_embedding is not None and self._cnn_store:
            norm = np.linalg.norm(cnn_embedding)
            if norm > 0:
                cnn_embedding = cnn_embedding / norm

            for sid, stored_vec in self._cnn_store.items():
                sim = float(np.dot(cnn_embedding, stored_vec))
                logger.info(f"  CNN similarity with {sid}: {sim:.4f}")
                if sim > best_sim:
                    best_sim = sim
                    best_match = sid

            logger.info(
                f"Best CNN match: {best_match} "
                f"(sim={best_sim:.4f}, threshold={settings.cnn_similarity_threshold})"
            )

        # ── Decision logic ────────────────────────────────────────────────
        student_id: Optional[str] = None
        confidence = 0.0
        method = "none"

        cnn_threshold = settings.cnn_similarity_threshold

        if best_match and best_sim >= cnn_threshold:
            lbph_agrees = (
                lbph_result is not None
                and lbph_result.get("passed")
                and lbph_result.get("student_id") == best_match
            )

            if lbph_agrees:
                confidence = best_sim * 100
                method = "hybrid"
                student_id = best_match

            elif not self.lbph.is_trained or lbph_result is None:
                confidence = best_sim * 100
                method = "cnn_only"
                student_id = best_match

            elif best_sim >= 0.70:
                confidence = best_sim * 100
                method = "cnn_override"
                student_id = best_match

            else:
                logger.info(
                    f"LBPH/CNN disagreement — CNN: {best_match} ({best_sim:.4f}), "
                    f"LBPH: {lbph_result.get('student_id')} "
                    f"(conf={lbph_result.get('confidence'):.2f})"
                )
                return {
                    "recognized": False,
                    "reason": "lbph_cnn_disagreement",
                    "bbox": face_data.get("bbox"),
                }

        elif lbph_result and lbph_result.get("passed") and not self._cnn_store:
            # No CNN at all — LBPH-only fallback
            lbph_sid = lbph_result.get("student_id")
            if lbph_sid:
                student_id = lbph_sid
                confidence = max(0.0, (1 - lbph_result["confidence"] / 100) * 100)
                method = "lbph_only"
                logger.info(f"LBPH-only match: {student_id} (confidence={confidence:.2f})")

        else:
            logger.info(
                f"No match — best_sim={best_sim:.4f} (threshold={cnn_threshold}), "
                f"lbph_passed={lbph_result.get('passed') if lbph_result else False}"
            )

        if not student_id:
            return {
                "recognized": False,
                "reason": "no_match",
                "bbox": face_data.get("bbox"),
            }

        # ── Resolve student info ──────────────────────────────────────────
        info: dict = {}
        for label_info in self._label_to_info.values():
            if label_info["student_id"] == student_id:
                info = label_info
                break

        if not info:
            logger.warning(f"student_id {student_id} matched but not in label map — stale cache?")
            return {
                "recognized": False,
                "reason": "stale_cache",
                "bbox": face_data.get("bbox"),
            }

        logger.info(
            f"✓ Recognized: {info.get('name')} "
            f"(confidence={round(confidence, 2)}, method={method})"
        )

        return {
            "recognized": True,
            "student_id": student_id,
            "name": info.get("name", "Unknown"),
            "confidence": round(confidence, 2),
            "method": method,
            "bbox": face_data.get("bbox"),
        }

    # ── Cache invalidation ────────────────────────────────────────────────

    def invalidate_cache(self):
        """Call after enrollment to force model reload on next frame."""
        self._cnn_store = {}
        self._label_to_info = {}
        self._loaded = False
        logger.info("Recognition cache invalidated")


# ── Singleton ─────────────────────────────────────────────────────────────
_recognition_service: Optional[RecognitionService] = None


def get_recognition_service() -> RecognitionService:
    global _recognition_service
    if _recognition_service is None:
        _recognition_service = RecognitionService()
    return _recognition_service