# # # """enrollment.py — Enroll student: extract faces → encrypt vectors → store in DB."""

# # # import os
# # # import pickle
# # # from pathlib import Path
# # # from typing import Optional
# # # import numpy as np
# # # from sqlalchemy import text
# # # from sqlalchemy.ext.asyncio import AsyncSession

# # # from app.utils.image_utils import extract_face_for_enrollment
# # # from app.services.lbph_service import get_lbph_service
# # # from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
# # # from app.utils.encryption import encrypt_bytes
# # # from app.core.config import get_settings

# # # settings = get_settings()


# # # class EnrollmentService:
# # #     def __init__(self):
# # #         self.lbph = get_lbph_service()
# # #         self.cnn = get_cnn_service()

# # #     async def enroll_student(
# # #         self,
# # #         db: AsyncSession,
# # #         student_id: str,
# # #         institution_id: str,
# # #         image_paths: list[str],
# # #     ) -> dict:
# # #         if not image_paths:
# # #             raise ValueError("At least one image required")

# # #         # Verify consent
# # #         row = (await db.execute(
# # #             text("SELECT consent_given FROM students WHERE id = :sid"),
# # #             {"sid": student_id},
# # #         )).fetchone()
# # #         if not row or not row[0]:
# # #             raise PermissionError("Student has not given biometric consent")

# # #         errors = []
# # #         lbph_histograms = []
# # #         cnn_embeddings = []

# # #         for path in image_paths:
# # #             try:
# # #                 result = extract_face_for_enrollment(path)
# # #                 if result is None:
# # #                     errors.append(f"No face detected in {Path(path).name}")
# # #                     continue
# # #                 lbph_histograms.append(self.lbph.compute_histogram(result["lbph_input"]))
# # #                 emb = self.cnn.embed(result["cnn_input"])
# # #                 if emb is not None:
# # #                     cnn_embeddings.append(emb)
# # #             except Exception as e:
# # #                 errors.append(f"Error processing {Path(path).name}: {e}")

# # #         if not lbph_histograms:
# # #             return {"success": False, "enrolled_count": 0, "errors": errors}

# # #         # Average + normalize CNN embeddings
# # #         if cnn_embeddings:
# # #             avg = np.mean(cnn_embeddings, axis=0)
# # #             norm = np.linalg.norm(avg)
# # #             avg = avg / norm if norm > 0 else avg
# # #             cnn_list = avg.tolist()
# # #         else:
# # #             cnn_list = [0.0] * CNN_VECTOR_DIM

# # #         # Get next LBPH label
# # #         lbph_label = (await db.execute(
# # #             text("SELECT COALESCE(MAX(lbph_label), 0) + 1 FROM face_vectors WHERE institution_id = :iid"),
# # #             {"iid": institution_id},
# # #         )).scalar()

# # #         # Upsert face vector
# # #         await db.execute(
# # #             text("""
# # #                 INSERT INTO face_vectors
# # #                     (student_id, institution_id, cnn_vector, lbph_histogram, lbph_label, model_version)
# # #                 VALUES
# # #                     (:sid, :iid, CAST(:cnn AS vector), :hist, :label, 'v1')
# # #                 ON CONFLICT (student_id) DO UPDATE SET
# # #                     cnn_vector = EXCLUDED.cnn_vector,
# # #                     lbph_histogram = EXCLUDED.lbph_histogram,
# # #                     lbph_label = EXCLUDED.lbph_label,
# # #                     updated_at = now()
# # #             """),
# # #             {
# # #                 "sid": student_id,
# # #                 "iid": institution_id,
# # #                 "cnn": str(cnn_list),
# # #                 "hist": lbph_histograms[0],
# # #                 "label": lbph_label,
# # #             },
# # #         )

# # #         await db.execute(
# # #             text("UPDATE students SET is_enrolled = true WHERE id = :sid"),
# # #             {"sid": student_id},
# # #         )

# # #         # Reload LBPH recognizer in memory
# # #         await self._reload_lbph(db, institution_id)

# # #         return {
# # #             "success": True,
# # #             "enrolled_count": len(lbph_histograms),
# # #             "lbph_label": lbph_label,
# # #             "errors": errors,
# # #         }

# # #     async def _reload_lbph(self, db: AsyncSession, institution_id: str):
# # #         """Reload all LBPH histograms from DB into in-memory recognizer."""
# # #         rows = (await db.execute(
# # #             text("SELECT student_id, lbph_histogram, lbph_label FROM face_vectors WHERE institution_id = :iid"),
# # #             {"iid": institution_id},
# # #         )).fetchall()

# # #         if not rows:
# # #             return

# # #         samples = []
# # #         for row in rows:
# # #             try:
# # #                 from app.utils.encryption import decrypt_bytes
# # #                 raw = decrypt_bytes(row[1])
# # #                 hist = pickle.loads(raw)
# # #                 # Reconstruct 200x200 face from histogram for training
# # #                 # We store the histogram directly — use a dummy face approach
# # #                 # Actually retrain using stored data
# # #                 samples.append((row[0], int(row[2])))
# # #             except Exception:
# # #                 pass

# # #         # Note: full retrain requires storing faces (we store histograms only)
# # #         # The recognizer is reloaded per-request from DB for recognition


# # # enrollment_service = EnrollmentService()
# # """enrollment.py — Enroll student: extract faces → encrypt vectors → store in DB."""

# # import pickle
# # from pathlib import Path
# # import numpy as np
# # from sqlalchemy import text
# # from sqlalchemy.ext.asyncio import AsyncSession

# # from app.utils.image_utils import extract_face_for_enrollment
# # from app.services.lbph_service import get_lbph_service
# # from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
# # from app.utils.encryption import encrypt_bytes, decrypt_bytes
# # from app.core.config import get_settings

# # settings = get_settings()


# # class EnrollmentService:
# #     def __init__(self):
# #         self.lbph = get_lbph_service()
# #         self.cnn = get_cnn_service()

# #     async def enroll_student(
# #         self,
# #         db: AsyncSession,
# #         student_id: str,
# #         institution_id: str,
# #         image_paths: list[str],
# #     ) -> dict:
# #         if not image_paths:
# #             raise ValueError("At least one image required")

# #         # Verify consent
# #         row = (await db.execute(
# #             text("SELECT consent_given FROM students WHERE id = :sid"),
# #             {"sid": student_id},
# #         )).fetchone()
# #         if not row or not row[0]:
# #             raise PermissionError("Student has not given biometric consent")

# #         errors = []
# #         face_images: list[np.ndarray] = []   # raw 200x200 grayscale faces for LBPH
# #         cnn_embeddings: list[np.ndarray] = []

# #         for path in image_paths:
# #             try:
# #                 result = extract_face_for_enrollment(path)
# #                 if result is None:
# #                     errors.append(f"No face detected in {Path(path).name}")
# #                     continue

# #                 # Keep the raw grayscale face for LBPH training
# #                 face_images.append(result["lbph_input"])

# #                 # CNN embedding
# #                 emb = self.cnn.embed(result["cnn_input"])
# #                 if emb is not None:
# #                     cnn_embeddings.append(emb)

# #             except Exception as e:
# #                 errors.append(f"Error processing {Path(path).name}: {e}")

# #         if not face_images:
# #             return {"success": False, "enrolled_count": 0, "errors": errors}

# #         # ── CNN vector ────────────────────────────────────────────────────
# #         if cnn_embeddings:
# #             avg = np.mean(cnn_embeddings, axis=0)
# #             norm = np.linalg.norm(avg)
# #             avg = avg / norm if norm > 0 else avg
# #             cnn_list = avg.tolist()
# #         else:
# #             cnn_list = [0.0] * CNN_VECTOR_DIM

# #         # ── Encrypt the best face image ──────────────────────────────────
# #         best_face = face_images[0]
# #         face_blob = encrypt_bytes(pickle.dumps(best_face))

# #         # ── LBPH histogram ───────────────────────────────────────────────
# #         lbph_histogram = self.lbph.compute_histogram(best_face)

# #         # ── Get next LBPH label ──────────────────────────────────────────
# #         existing_label = (await db.execute(
# #             text("SELECT lbph_label FROM face_vectors WHERE student_id = :sid"),
# #             {"sid": student_id},
# #         )).scalar()

# #         if existing_label is not None:
# #             lbph_label = int(existing_label)
# #         else:
# #             lbph_label = (await db.execute(
# #                 text("""
# #                     SELECT COALESCE(MAX(lbph_label), 0) + 1
# #                     FROM face_vectors
# #                     WHERE institution_id = :iid
# #                 """),
# #                 {"iid": institution_id},
# #             )).scalar()

# #         # ── Upsert face_vectors row ──────────────────────────────────────
# #         await db.execute(
# #             text("""
# #                 INSERT INTO face_vectors
# #                     (student_id, institution_id, cnn_vector, lbph_histogram,
# #                      lbph_label, face_image, model_version)
# #                 VALUES
# #                     (:sid, :iid, CAST(:cnn AS vector), :hist,
# #                      :label, :face_img, 'v1')
# #                 ON CONFLICT (student_id) DO UPDATE SET
# #                     cnn_vector    = EXCLUDED.cnn_vector,
# #                     lbph_histogram = EXCLUDED.lbph_histogram,
# #                     lbph_label    = EXCLUDED.lbph_label,
# #                     face_image    = EXCLUDED.face_image,
# #                     updated_at    = now()
# #             """),
# #             {
# #                 "sid": student_id,
# #                 "iid": institution_id,
# #                 "cnn": str(cnn_list),
# #                 "hist": lbph_histogram,
# #                 "label": lbph_label,
# #                 "face_img": face_blob,
# #             },
# #         )

# #         await db.execute(
# #             text("UPDATE students SET is_enrolled = true WHERE id = :sid"),
# #             {"sid": student_id},
# #         )

# #         # ── Retrain LBPH ─────────────────────────────────────────────────
# #         await self._reload_lbph(db, institution_id)

# #         return {
# #             "success": True,
# #             "enrolled_count": len(face_images),
# #             "lbph_label": lbph_label,
# #             "cnn_enrolled": len(cnn_embeddings) > 0,
# #             "errors": errors,
# #         }

# #     async def _reload_lbph(self, db: AsyncSession, institution_id: str):
# #         rows = (await db.execute(
# #             text("""
# #                 SELECT fv.student_id, fv.lbph_label, fv.face_image
# #                 FROM face_vectors fv
# #                 JOIN students s ON s.id = fv.student_id
# #                 WHERE fv.institution_id = :iid
# #                   AND s.is_enrolled = TRUE
# #                   AND s.consent_given = TRUE
# #                   AND fv.face_image IS NOT NULL
# #             """),
# #             {"iid": institution_id},
# #         )).fetchall()

# #         if not rows:
# #             return

# #         samples = []
# #         for row in rows:
# #             student_id = str(row[0])
# #             lbph_label = int(row[1])
# #             face_blob = row[2]
# #             try:
# #                 raw = decrypt_bytes(face_blob)
# #                 face_img = pickle.loads(raw)
# #                 samples.append((face_img, lbph_label, student_id))
# #             except Exception as e:
# #                 import logging
# #                 logging.getLogger(__name__).warning(
# #                     f"Could not decode face image for student {student_id}: {e}"
# #                 )

# #         if samples:
# #             self.lbph.train(samples)
# #             import logging
# #             logging.getLogger(__name__).info(
# #                 f"LBPH retrained with {len(samples)} samples for institution {institution_id}"
# #             )


# # enrollment_service = EnrollmentService()

# # # ── Bulk Re‑Enrollment Helper ──────────────────────────────────────────
# # from app.db.session import async_session

# # # async def bulk_reenroll_students(institution_id: str):
# # #     async with async_session() as db:
# # #         rows = (await db.execute(
# # #             text("""
# # #                 SELECT s.id, s.full_name, fv.institution_id, fv.face_image
# # #                 FROM students s
# # #                 JOIN face_vectors fv ON fv.student_id = s.id
# # #                 WHERE fv.institution_id = :iid
# # #                   AND s.consent_given = TRUE
# # #             """),
# # #             {"iid": institution_id},
# # #         )).fetchall()

# # #         if not rows:
# # #             print("No students found for re-enrollment.")
# # #             return

# # #         refreshed = 0
# # #         for row in rows:
# # #             student_id = str(row[0])
# # #             full_name = row[1]
# # #             face_blob = row[3]

# # #             try:
# # #                 raw = decrypt_bytes(face_blob)
# # #                 face_img = pickle.loads(raw)

# # #                 # Recompute CNN + LBPH using stored face image
# # #                 result = await enrollment_service.enroll_student(
# # #                     db=db,
# # #                     student_id=student_id,
# # #                     institution_id=institution_id,
# # #                     image_paths=[str(Path(f"/tmp/{student_id}.jpg"))]  # dummy path
# # #                 )
# # #                 refreshed += 1
# # #                 print(f"✓ Re-enrolled {full_name} ({student_id})")
# # #             except Exception as e:
# # #                 print(f"❌ Error re-enrolling {student_id}: {e}")

# # #         await db.commit()
# # #         print(f"Bulk re-enrollment complete. Refreshed {refreshed} students.")


# # # if __name__ == "__main__":
# # #     import asyncio
# # #     institution_id = "c0fc957d-2171-4f8d-a0be-404e0fbafc07"

# # #     async def main():
# # #         await bulk_reenroll_students(institution_id)

# # #     asyncio.run(main())
# # async def bulk_reenroll_students(institution_id: str):
# #     async with async_session() as db:
# #         rows = (await db.execute(
# #             text("""
# #                 SELECT s.id, s.full_name, fv.institution_id, fv.face_image
# #                 FROM students s
# #                 JOIN face_vectors fv ON fv.student_id = s.id
# #                 WHERE fv.institution_id = :iid
# #                   AND s.consent_given = TRUE
# #             """),
# #             {"iid": institution_id},
# #         )).fetchall()

# #         if not rows:
# #             print("No students found for re-enrollment.")
# #             return

# #         refreshed = 0
# #         for row in rows:
# #             student_id = str(row[0])
# #             full_name = row[1]
# #             face_blob = row[3]

# #             try:
# #                 raw = decrypt_bytes(face_blob)
# #                 face_img = pickle.loads(raw)   # numpy array

# #                 # Recompute CNN + LBPH directly from face image
# #                 cnn_embeddings = [enrollment_service.cnn.embed(face_img)]
# #                 lbph_histogram = enrollment_service.lbph.compute_histogram(face_img)

# #                 # Upsert DB row
# #                 await db.execute(
# #                     text("""
# #                         UPDATE face_vectors
# #                         SET cnn_vector = CAST(:cnn AS vector),
# #                             lbph_histogram = :hist,
# #                             updated_at = now()
# #                         WHERE student_id = :sid
# #                     """),
# #                     {
# #                         "sid": student_id,
# #                         "cnn": str(cnn_embeddings[0].tolist()),
# #                         "hist": lbph_histogram,
# #                     },
# #                 )

# #                 refreshed += 1
# #                 print(f"✓ Re-enrolled {full_name} ({student_id})")

# #             except Exception as e:
# #                 print(f"❌ Error re-enrolling {student_id}: {e}")

# #         await db.commit()
# #         print(f"Bulk re-enrollment complete. Refreshed {refreshed} students.")
# """enrollment.py — Enroll student: extract faces → encrypt vectors → store in DB."""

# import pickle
# import numpy as np
# from pathlib import Path
# from sqlalchemy import text
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.utils.image_utils import extract_face_for_enrollment
# from app.services.lbph_service import get_lbph_service
# from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
# from app.utils.encryption import encrypt_bytes, decrypt_bytes
# from app.core.config import get_settings

# settings = get_settings()


# class EnrollmentService:
#     def __init__(self):
#         self.lbph = get_lbph_service()
#         self.cnn = get_cnn_service()

#     async def enroll_student(
#         self,
#         db: AsyncSession,
#         student_id: str,
#         institution_id: str,
#         image_paths: list[str],
#     ) -> dict:
#         if not image_paths:
#             raise ValueError("At least one image required")

#         # Verify consent
#         row = (await db.execute(
#             text("SELECT consent_given FROM students WHERE id = :sid"),
#             {"sid": student_id},
#         )).fetchone()
#         if not row or not row[0]:
#             raise PermissionError("Student has not given biometric consent")

#         errors = []
#         face_images: list[np.ndarray] = []
#         cnn_embeddings: list[np.ndarray] = []

#         for path in image_paths:
#             try:
#                 result = extract_face_for_enrollment(path)
#                 if result is None:
#                     errors.append(f"No face detected in {Path(path).name}")
#                     continue

#                 face_images.append(result["lbph_input"])
#                 emb = self.cnn.embed(result["cnn_input"])
#                 if emb is not None:
#                     cnn_embeddings.append(emb)

#             except Exception as e:
#                 errors.append(f"Error processing {Path(path).name}: {e}")

#         if not face_images:
#             return {"success": False, "enrolled_count": 0, "errors": errors}

#         # CNN vector
#         if cnn_embeddings:
#             avg = np.mean(cnn_embeddings, axis=0)
#             norm = np.linalg.norm(avg)
#             avg = avg / norm if norm > 0 else avg
#             cnn_list = avg.tolist()
#         else:
#             cnn_list = [0.0] * CNN_VECTOR_DIM

#         # Encrypt canonical face
#         best_face = face_images[0]
#         face_blob = encrypt_bytes(pickle.dumps(best_face))

#         # LBPH histogram
#         lbph_histogram = self.lbph.compute_histogram(best_face)

#         # LBPH label
#         existing_label = (await db.execute(
#             text("SELECT lbph_label FROM face_vectors WHERE student_id = :sid"),
#             {"sid": student_id},
#         )).scalar()

#         if existing_label is not None:
#             lbph_label = int(existing_label)
#         else:
#             lbph_label = (await db.execute(
#                 text("""
#                     SELECT COALESCE(MAX(lbph_label), 0) + 1
#                     FROM face_vectors
#                     WHERE institution_id = :iid
#                 """),
#                 {"iid": institution_id},
#             )).scalar()

#         # Upsert face_vectors
#         await db.execute(
#             text("""
#                 INSERT INTO face_vectors
#                     (student_id, institution_id, cnn_vector, lbph_histogram,
#                      lbph_label, face_image, model_version)
#                 VALUES
#                     (:sid, :iid, CAST(:cnn AS vector), :hist,
#                      :label, :face_img, 'v1')
#                 ON CONFLICT (student_id) DO UPDATE SET
#                     cnn_vector    = EXCLUDED.cnn_vector,
#                     lbph_histogram = EXCLUDED.lbph_histogram,
#                     lbph_label    = EXCLUDED.lbph_label,
#                     face_image    = EXCLUDED.face_image,
#                     updated_at    = now()
#             """),
#             {
#                 "sid": student_id,
#                 "iid": institution_id,
#                 "cnn": str(cnn_list),
#                 "hist": lbph_histogram,
#                 "label": lbph_label,
#                 "face_img": face_blob,
#             },
#         )

#         await db.execute(
#             text("UPDATE students SET is_enrolled = true WHERE id = :sid"),
#             {"sid": student_id},
#         )

#         # Retrain LBPH
#         await self._reload_lbph(db, institution_id)

#         return {
#             "success": True,
#             "enrolled_count": len(face_images),
#             "lbph_label": lbph_label,
#             "cnn_enrolled": len(cnn_embeddings) > 0,
#             "errors": errors,
#         }

#     async def _reload_lbph(self, db: AsyncSession, institution_id: str):
#         rows = (await db.execute(
#             text("""
#                 SELECT fv.student_id, fv.lbph_label, fv.face_image
#                 FROM face_vectors fv
#                 JOIN students s ON s.id = fv.student_id
#                 WHERE fv.institution_id = :iid
#                   AND s.is_enrolled = TRUE
#                   AND s.consent_given = TRUE
#                   AND fv.face_image IS NOT NULL
#             """),
#             {"iid": institution_id},
#         )).fetchall()

#         if not rows:
#             return

#         samples = []
#         for row in rows:
#             student_id = str(row[0])
#             lbph_label = int(row[1])
#             face_blob = row[2]
#             try:
#                 raw = decrypt_bytes(face_blob)
#                 face_img = pickle.loads(raw)
#                 samples.append((face_img, lbph_label, student_id))
#             except Exception as e:
#                 import logging
#                 logging.getLogger(__name__).warning(
#                     f"Could not decode face image for student {student_id}: {e}"
#                 )

#         if samples:
#             self.lbph.train(samples)
#             import logging
#             logging.getLogger(__name__).info(
#                 f"LBPH retrained with {len(samples)} samples for institution {institution_id}"
#             )


# enrollment_service = EnrollmentService()

# # ── Bulk Re‑Enrollment ────────────────────────────────────────────────
# from app.db.session import async_session

# async def bulk_reenroll_students(institution_id: str):
#     async with async_session() as db:
#         rows = (await db.execute(
#             text("""
#                 SELECT s.id, s.full_name, fv.institution_id, fv.face_image
#                 FROM students s
#                 JOIN face_vectors fv ON fv.student_id = s.id
#                 WHERE fv.institution_id = :iid
#                   AND s.consent_given = TRUE
#             """),
#             {"iid": institution_id},
#         )).fetchall()

#         if not rows:
#             print("No students found for re-enrollment.")
#             return

#         refreshed = 0
#         for row in rows:
#             student_id = str(row[0])
#             full_name = row[1]
#             face_blob = row[3]

#             try:
#                 raw = decrypt_bytes(face_blob)
#                 face_img = pickle.loads(raw)

#                 # Recompute CNN + LBPH directly
#                 emb = enrollment_service.cnn.embed(face_img)
#                 cnn_list = emb.tolist() if emb is not None else [0.0] * CNN_VECTOR_DIM
#                 lbph_histogram = enrollment_service.lbph.compute_histogram(face_img)

#                 await db.execute(
#                     text("""
#                         UPDATE face_vectors
#                         SET cnn_vector = CAST(:cnn AS vector),
#                             lbph_histogram = :hist,
#                             updated_at = now()
#                         WHERE student_id = :sid
#                     """),
#                     {
#                         "sid": student_id,
#                         "cnn": str(cnn_list),
#                         "hist": lbph_histogram,
#                     },
#                 )

#                 refreshed += 1
#                 print(f"✓ Re-enrolled {full_name} ({student_id})")

#             except Exception as e:
#                 print(f"❌ Error re-enrolling {student_id}: {e}")

#         await db.commit()
#         await enrollment_service._reload_lbph(db, institution_id)
#         print(f"Bulk re-enrollment complete. Refreshed {refreshed} students.")


# if __name__ == "__main__":
#     import asyncio
#     institution_id = "c0fc957d-2171-4f8d-a0be-404e0fbafc07"

#     async def main():
#         await bulk_reenroll_students(institution_id)

#     asyncio.run(main())
"""enrollment.py — Enroll student: extract faces → encrypt vectors → store in DB."""

import pickle
import numpy as np
import cv2
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.image_utils import extract_face_for_enrollment
from app.services.lbph_service import get_lbph_service
from app.services.cnn_service import get_cnn_service, CNN_VECTOR_DIM
from app.utils.encryption import encrypt_bytes, decrypt_bytes
from app.core.config import get_settings

settings = get_settings()


class EnrollmentService:
    def __init__(self):
        self.lbph = get_lbph_service()
        self.cnn = get_cnn_service()

    async def enroll_student(
        self,
        db: AsyncSession,
        student_id: str,
        institution_id: str,
        image_paths: list[str],
    ) -> dict:
        if not image_paths:
            raise ValueError("At least one image required")

        # Verify consent
        row = (await db.execute(
            text("SELECT consent_given FROM students WHERE id = :sid"),
            {"sid": student_id},
        )).fetchone()
        if not row or not row[0]:
            raise PermissionError("Student has not given biometric consent")

        errors = []
        face_images: list[np.ndarray] = []
        cnn_embeddings: list[np.ndarray] = []

        for path in image_paths:
            try:
                result = extract_face_for_enrollment(path)
                if result is None:
                    errors.append(f"No face detected in {Path(path).name}")
                    continue

                face_images.append(result["lbph_input"])

                # Convert grayscale → RGB before CNN
                cnn_input = result["cnn_input"]
                if len(cnn_input.shape) == 2:
                    cnn_input = cv2.cvtColor(cnn_input, cv2.COLOR_GRAY2RGB)

                emb = self.cnn.embed(cnn_input)
                if emb is not None:
                    cnn_embeddings.append(emb)

            except Exception as e:
                errors.append(f"Error processing {Path(path).name}: {e}")

        if not face_images:
            return {"success": False, "enrolled_count": 0, "errors": errors}

        # CNN vector
        if cnn_embeddings:
            avg = np.mean(cnn_embeddings, axis=0)
            norm = np.linalg.norm(avg)
            avg = avg / norm if norm > 0 else avg
            cnn_list = avg.tolist()
        else:
            cnn_list = [0.0] * CNN_VECTOR_DIM

        # Encrypt canonical face
        best_face = face_images[0]
        face_blob = encrypt_bytes(pickle.dumps(best_face))

        # LBPH histogram
        lbph_histogram = self.lbph.compute_histogram(best_face)

        # LBPH label
        existing_label = (await db.execute(
            text("SELECT lbph_label FROM face_vectors WHERE student_id = :sid"),
            {"sid": student_id},
        )).scalar()

        if existing_label is not None:
            lbph_label = int(existing_label)
        else:
            lbph_label = (await db.execute(
                text("""
                    SELECT COALESCE(MAX(lbph_label), 0) + 1
                    FROM face_vectors
                    WHERE institution_id = :iid
                """),
                {"iid": institution_id},
            )).scalar()

        # Upsert face_vectors
        await db.execute(
            text("""
                INSERT INTO face_vectors
                    (student_id, institution_id, cnn_vector, lbph_histogram,
                     lbph_label, face_image, model_version)
                VALUES
                    (:sid, :iid, CAST(:cnn AS vector), :hist,
                     :label, :face_img, 'v1')
                ON CONFLICT (student_id) DO UPDATE SET
                    cnn_vector    = EXCLUDED.cnn_vector,
                    lbph_histogram = EXCLUDED.lbph_histogram,
                    lbph_label    = EXCLUDED.lbph_label,
                    face_image    = EXCLUDED.face_image,
                    updated_at    = now()
            """),
            {
                "sid": student_id,
                "iid": institution_id,
                "cnn": str(cnn_list),
                "hist": lbph_histogram,
                "label": lbph_label,
                "face_img": face_blob,
            },
        )

        await db.execute(
            text("UPDATE students SET is_enrolled = true WHERE id = :sid"),
            {"sid": student_id},
        )

        # Retrain LBPH
        await self._reload_lbph(db, institution_id)

        return {
            "success": True,
            "enrolled_count": len(face_images),
            "lbph_label": lbph_label,
            "cnn_enrolled": len(cnn_embeddings) > 0,
            "errors": errors,
        }

    async def _reload_lbph(self, db: AsyncSession, institution_id: str):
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
            return

        samples = []
        for row in rows:
            student_id = str(row[0])
            lbph_label = int(row[1])
            face_blob = row[2]
            try:
                raw = decrypt_bytes(face_blob)
                face_img = pickle.loads(raw)
                samples.append((face_img, lbph_label, student_id))
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(
                    f"Could not decode face image for student {student_id}: {e}"
                )

        if samples:
            self.lbph.train(samples)
            import logging
            logging.getLogger(__name__).info(
                f"LBPH retrained with {len(samples)} samples for institution {institution_id}"
            )


enrollment_service = EnrollmentService()

# ── Bulk Re‑Enrollment ────────────────────────────────────────────────
async def bulk_reenroll_students(institution_id: str):
    async with async_session() as db:
        rows = (await db.execute(
            text("""
                SELECT s.id, s.full_name, fv.institution_id, fv.face_image
                FROM students s
                JOIN face_vectors fv ON fv.student_id = s.id
                WHERE fv.institution_id = :iid
                  AND s.consent_given = TRUE
            """),
            {"iid": institution_id},
        )).fetchall()

        if not rows:
            print("No students found for re-enrollment.")
            return

        refreshed = 0
        for row in rows:
            student_id = str(row[0])
            full_name = row[1]
            face_blob = row[3]

            try:
                raw = decrypt_bytes(face_blob)
                face_img = pickle.loads(raw)   # 200x200 grayscale

                # Convert grayscale → RGB for CNN
                if len(face_img.shape) == 2:
                    face_rgb = cv2.cvtColor(face_img, cv2.COLOR_GRAY2RGB)
                else:
                    face_rgb = face_img

                emb = enrollment_service.cnn.embed(face_rgb)
                cnn_list = emb.tolist() if emb is not None else [0.0] * CNN_VECTOR_DIM
                lbph_histogram = enrollment_service.lbph.compute_histogram(face_img)

                await db.execute(
                    text("""
                        UPDATE face_vectors
                        SET cnn_vector = CAST(:cnn AS vector),
                            lbph_histogram = :hist,
                            updated_at = now()
                        WHERE student_id = :sid
                    """),
                    {
                        "sid": student_id,
                        "cnn": str(cnn_list),
                        "hist": lbph_histogram,
                    },
                )

                refreshed += 1
                print(f"✓ Re-enrolled {full_name} ({student_id})")

            except Exception as e:
                print(f"❌ Error re-enrolling {student_id}: {e}")

        await db.commit()
        await enrollment_service._reload_lbph(db, institution_id)
        print(f"Bulk re-enrollment complete. Refreshed {refreshed} students.")


if __name__ == "__main__":
    import asyncio
    from app.db.session import async_session

    institution_id = "c0fc957d-2171-4f8d-a0be-404e0fbafc07"

    async def main():
        await bulk_reenroll_students(institution_id)

    asyncio.run(main())
