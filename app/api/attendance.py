# # """attendance.py — Real-time face recognition attendance marking."""

# # import base64
# # import json
# # from datetime import date, datetime
# # from typing import Annotated, Optional

# # import cv2
# # import numpy as np
# # from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
# # from fastapi.responses import StreamingResponse
# # from pydantic import BaseModel
# # from sqlalchemy import text
# # from sqlalchemy.ext.asyncio import AsyncSession

# # from app.core.database import get_db, AsyncSessionLocal
# # from app.api.auth import get_current_user
# # from app.services.recognition import get_recognition_service
# # from app.utils.image_utils import frame_to_jpeg_bytes

# # router = APIRouter()
# # CurrentUser = Annotated[dict, Depends(get_current_user)]


# # class ManualAttendance(BaseModel):
# #     student_id: str
# #     class_id: Optional[str] = None
# #     status: str = "present"


# # async def _mark_attendance(db: AsyncSession, student_id: str, institution_id: str,
# #                            class_id: Optional[str], confidence: float, method: str) -> dict:
# #     """Mark attendance, avoiding duplicates for same day."""
# #     today = date.today()

# #     existing = (await db.execute(
# #         text("""
# #             SELECT id FROM attendance_logs
# #             WHERE student_id = :sid AND institution_id = :iid
# #               AND DATE(marked_at) = :today
# #               AND (:class_id::uuid IS NULL OR class_id = :class_id::uuid)
# #         """),
# #         {"sid": student_id, "iid": institution_id, "today": today,
# #          "class_id": class_id},
# #     )).fetchone()

# #     if existing:
# #         return {"already_marked": True, "attendance_id": str(existing[0])}

# #     result = await db.execute(
# #         text("""
# #             INSERT INTO attendance_logs
# #                 (student_id, institution_id, class_id, confidence, method, status)
# #             VALUES (:sid, :iid, :class_id, :conf, :method, 'present')
# #             RETURNING id, marked_at
# #         """),
# #         {
# #             "sid": student_id,
# #             "iid": institution_id,
# #             "class_id": class_id,
# #             "conf": str(round(confidence, 2)),
# #             "method": method,
# #         },
# #     )
# #     row = result.fetchone()
# #     return {"attendance_id": str(row[0]), "marked_at": row[1].isoformat(), "already_marked": False}


# # @router.websocket("/ws/{institution_id}")
# # async def attendance_websocket(
# #     websocket: WebSocket,
# #     institution_id: str,
# # ):
# #     """
# #     WebSocket endpoint for real-time attendance.
    
# #     Client sends: JSON { "frame": "<base64 jpeg>", "class_id": "optional-uuid" }
# #     Server sends: JSON { "recognized": bool, "student_id": str, "name": str,
# #                          "confidence": float, "attendance_marked": bool, "bbox": [...] }
# #     """
# #     await websocket.accept()
# #     recognition = get_recognition_service()

# #     async with AsyncSessionLocal() as db:
# #         # Pre-load models
# #         await recognition.load_models(db, institution_id)

# #         try:
# #             while True:
# #                 data = await websocket.receive_text()
# #                 msg = json.loads(data)

# #                 frame_b64 = msg.get("frame")
# #                 class_id = msg.get("class_id")

# #                 if not frame_b64:
# #                     await websocket.send_json({"error": "No frame provided"})
# #                     continue

# #                 # Decode base64 frame
# #                 frame_bytes = base64.b64decode(frame_b64)
# #                 nparr = np.frombuffer(frame_bytes, np.uint8)
# #                 frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

# #                 if frame is None:
# #                     await websocket.send_json({"error": "Invalid frame"})
# #                     continue

# #                 # Recognize
# #                 result = await recognition.recognize_frame(db, institution_id, frame)

# #                 if result is None or not result.get("recognized"):
# #                     await websocket.send_json({
# #                         "recognized": False,
# #                         "reason": result.get("reason", "no_face") if result else "no_face",
# #                         "bbox": result.get("bbox") if result else None,
# #                     })
# #                     continue

# #                 # Mark attendance
# #                 attendance = await _mark_attendance(
# #                     db=db,
# #                     student_id=result["student_id"],
# #                     institution_id=institution_id,
# #                     class_id=class_id,
# #                     confidence=result["confidence"],
# #                     method=result["method"],
# #                 )
# #                 await db.commit()

# #                 await websocket.send_json({
# #                     "recognized": True,
# #                     "student_id": result["student_id"],
# #                     "name": result["name"],
# #                     "confidence": result["confidence"],
# #                     "method": result["method"],
# #                     "bbox": list(result["bbox"]) if result.get("bbox") else None,
# #                     "attendance_marked": not attendance["already_marked"],
# #                     "already_marked": attendance["already_marked"],
# #                 })

# #         except WebSocketDisconnect:
# #             pass
# #         except Exception as e:
# #             await websocket.send_json({"error": str(e)})


# # @router.post("/mark-manual", summary="Manually mark attendance")
# # async def mark_manual(
# #     body: ManualAttendance,
# #     user: CurrentUser,
# #     db: AsyncSession = Depends(get_db),
# # ):
# #     result = await _mark_attendance(
# #         db=db,
# #         student_id=body.student_id,
# #         institution_id=user["institution_id"],
# #         class_id=body.class_id,
# #         confidence=100.0,
# #         method="manual",
# #     )
# #     return result


# # @router.get("/today", summary="Get today's attendance")
# # async def today_attendance(
# #     user: CurrentUser,
# #     db: AsyncSession = Depends(get_db),
# #     class_id: Optional[str] = None,
# # ):
# #     rows = (await db.execute(
# #         text("""
# #             SELECT al.id, s.full_name, s.student_code, al.marked_at,
# #                    al.confidence, al.method, al.status, al.class_id
# #             FROM attendance_logs al
# #             JOIN students s ON s.id = al.student_id
# #             WHERE al.institution_id = :iid
# #               AND DATE(al.marked_at) = CURRENT_DATE
# #               AND (:class_id::uuid IS NULL OR al.class_id = :class_id::uuid)
# #             ORDER BY al.marked_at DESC
# #         """),
# #         {"iid": user["institution_id"], "class_id": class_id},
# #     )).fetchall()

# #     return [
# #         {
# #             "id": str(r[0]),
# #             "student_name": r[1],
# #             "student_code": r[2],
# #             "marked_at": r[3].isoformat(),
# #             "confidence": r[4],
# #             "method": r[5],
# #             "status": r[6],
# #             "class_id": str(r[7]) if r[7] else None,
# #         }
# #         for r in rows
# #     ]


# # @router.get("/report", summary="Attendance report by date range")
# # async def attendance_report(
# #     user: CurrentUser,
# #     db: AsyncSession = Depends(get_db),
# #     from_date: str = None,
# #     to_date: str = None,
# #     class_id: Optional[str] = None,
# # ):
# #     rows = (await db.execute(
# #         text("""
# #             SELECT s.full_name, s.student_code,
# #                    COUNT(*) as days_present,
# #                    MIN(al.marked_at) as first_seen,
# #                    MAX(al.marked_at) as last_seen
# #             FROM attendance_logs al
# #             JOIN students s ON s.id = al.student_id
# #             WHERE al.institution_id = :iid
# #               AND (:from_date::date IS NULL OR DATE(al.marked_at) >= :from_date::date)
# #               AND (:to_date::date IS NULL OR DATE(al.marked_at) <= :to_date::date)
# #               AND (:class_id::uuid IS NULL OR al.class_id = :class_id::uuid)
# #             GROUP BY s.id, s.full_name, s.student_code
# #             ORDER BY s.full_name
# #         """),
# #         {"iid": user["institution_id"], "from_date": from_date,
# #          "to_date": to_date, "class_id": class_id},
# #     )).fetchall()

# #     return [
# #         {
# #             "student_name": r[0],
# #             "student_code": r[1],
# #             "days_present": r[2],
# #             "first_seen": r[3].isoformat() if r[3] else None,
# #             "last_seen": r[4].isoformat() if r[4] else None,
# #         }
# #         for r in rows
# #     ]
# """attendance.py — Real-time face recognition attendance marking."""

# import base64
# import json
# import uuid as uuid_lib
# from datetime import date, datetime
# from typing import Annotated, Optional

# import cv2
# import numpy as np
# from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
# from fastapi.responses import StreamingResponse
# from pydantic import BaseModel
# from sqlalchemy import text
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.core.database import get_db, AsyncSessionLocal
# from app.api.auth import get_current_user
# from app.services.recognition import get_recognition_service
# from app.utils.image_utils import frame_to_jpeg_bytes

# router = APIRouter()
# CurrentUser = Annotated[dict, Depends(get_current_user)]


# class ManualAttendance(BaseModel):
#     student_id: str
#     class_id: Optional[str] = None
#     status: str = "present"


# async def _mark_attendance(db: AsyncSession, student_id: str, institution_id: str,
#                            class_id: Optional[str], confidence: float, method: str) -> dict:
#     """Mark attendance, avoiding duplicates for same day."""
#     today = date.today()

#     check_sql = """
#         SELECT id FROM attendance_logs
#         WHERE student_id = :sid AND institution_id = :iid
#           AND DATE(marked_at) = :today
#     """
#     params = {"sid": student_id, "iid": institution_id, "today": today}

#     if class_id:
#         check_sql += " AND class_id = :class_id"
#         params["class_id"] = uuid_lib.UUID(class_id)

#     existing = (await db.execute(text(check_sql), params)).fetchone()

#     if existing:
#         return {"already_marked": True, "attendance_id": str(existing[0])}

#     result = await db.execute(
#         text("""
#             INSERT INTO attendance_logs
#                 (student_id, institution_id, class_id, confidence, method, status)
#             VALUES (:sid, :iid, :class_id, :conf, :method, 'present')
#             RETURNING id, marked_at
#         """),
#         {
#             "sid": student_id,
#             "iid": institution_id,
#             "class_id": uuid_lib.UUID(class_id) if class_id else None,
#             "conf": str(round(confidence, 2)),
#             "method": method,
#         },
#     )
#     row = result.fetchone()
#     return {"attendance_id": str(row[0]), "marked_at": row[1].isoformat(), "already_marked": False}


# @router.websocket("/ws/{institution_id}")
# async def attendance_websocket(
#     websocket: WebSocket,
#     institution_id: str,
# ):
#     await websocket.accept()
#     recognition = get_recognition_service()

#     async with AsyncSessionLocal() as db:
#         await recognition.load_models(db, institution_id)

#         try:
#             while True:
#                 data = await websocket.receive_text()
#                 msg = json.loads(data)

#                 frame_b64 = msg.get("frame")
#                 class_id = msg.get("class_id")

#                 if not frame_b64:
#                     await websocket.send_json({"error": "No frame provided"})
#                     continue

#                 frame_bytes = base64.b64decode(frame_b64)
#                 nparr = np.frombuffer(frame_bytes, np.uint8)
#                 frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

#                 if frame is None:
#                     await websocket.send_json({"error": "Invalid frame"})
#                     continue

#                 result = await recognition.recognize_frame(db, institution_id, frame)

#                 if result is None or not result.get("recognized"):
#                     await websocket.send_json({
#                         "recognized": False,
#                         "reason": result.get("reason", "no_face") if result else "no_face",
#                         "bbox": result.get("bbox") if result else None,
#                     })
#                     continue

#                 attendance = await _mark_attendance(
#                     db=db,
#                     student_id=result["student_id"],
#                     institution_id=institution_id,
#                     class_id=class_id,
#                     confidence=result["confidence"],
#                     method=result["method"],
#                 )
#                 await db.commit()

#                 await websocket.send_json({
#                     "recognized": True,
#                     "student_id": result["student_id"],
#                     "name": result["name"],
#                     "confidence": result["confidence"],
#                     "method": result["method"],
#                     "bbox": list(result["bbox"]) if result.get("bbox") else None,
#                     "attendance_marked": not attendance["already_marked"],
#                     "already_marked": attendance["already_marked"],
#                 })

#         except WebSocketDisconnect:
#             pass
#         except Exception as e:
#             try:
#                 await websocket.send_json({"error": str(e)})
#             except Exception:
#                 pass  # client already disconnected


# @router.post("/mark-manual", summary="Manually mark attendance")
# async def mark_manual(
#     body: ManualAttendance,
#     user: CurrentUser,
#     db: AsyncSession = Depends(get_db),
# ):
#     result = await _mark_attendance(
#         db=db,
#         student_id=body.student_id,
#         institution_id=user["institution_id"],
#         class_id=body.class_id,
#         confidence=100.0,
#         method="manual",
#     )
#     return result


# @router.get("/today", summary="Get today's attendance")
# async def today_attendance(
#     user: CurrentUser,
#     db: AsyncSession = Depends(get_db),
#     class_id: Optional[str] = None,
# ):
#     sql = """
#         SELECT al.id, s.full_name, s.student_code, al.marked_at,
#                al.confidence, al.method, al.status, al.class_id
#         FROM attendance_logs al
#         JOIN students s ON s.id = al.student_id
#         WHERE al.institution_id = :iid
#           AND DATE(al.marked_at) = CURRENT_DATE
#     """
#     params = {"iid": user["institution_id"]}

#     if class_id:
#         sql += " AND al.class_id = :class_id"
#         params["class_id"] = uuid_lib.UUID(class_id)

#     sql += " ORDER BY al.marked_at DESC"

#     rows = (await db.execute(text(sql), params)).fetchall()

#     return [
#         {
#             "id": str(r[0]),
#             "student_name": r[1],
#             "student_code": r[2],
#             "marked_at": r[3].isoformat(),
#             "confidence": r[4],
#             "method": r[5],
#             "status": r[6],
#             "class_id": str(r[7]) if r[7] else None,
#         }
#         for r in rows
#     ]


# @router.get("/report", summary="Attendance report by date range")
# async def attendance_report(
#     user: CurrentUser,
#     db: AsyncSession = Depends(get_db),
#     from_date: str = None,
#     to_date: str = None,
#     class_id: Optional[str] = None,
# ):
#     sql = """
#         SELECT s.full_name, s.student_code,
#                COUNT(*) as days_present,
#                MIN(al.marked_at) as first_seen,
#                MAX(al.marked_at) as last_seen
#         FROM attendance_logs al
#         JOIN students s ON s.id = al.student_id
#         WHERE al.institution_id = :iid
#     """
#     params = {"iid": user["institution_id"]}

#     if from_date:
#         sql += " AND DATE(al.marked_at) >= :from_date"
#         params["from_date"] = from_date

#     if to_date:
#         sql += " AND DATE(al.marked_at) <= :to_date"
#         params["to_date"] = to_date

#     if class_id:
#         sql += " AND al.class_id = :class_id"
#         params["class_id"] = uuid_lib.UUID(class_id)

#     sql += " GROUP BY s.id, s.full_name, s.student_code ORDER BY s.full_name"

#     rows = (await db.execute(text(sql), params)).fetchall()

#     return [
#         {
#             "student_name": r[0],
#             "student_code": r[1],
#             "days_present": r[2],
#             "first_seen": r[3].isoformat() if r[3] else None,
#             "last_seen": r[4].isoformat() if r[4] else None,
#         }
#         for r in rows
#     ]
"""attendance.py — Real-time face recognition attendance marking."""

import base64
import json
import logging
import traceback
import uuid as uuid_lib
from datetime import date
from typing import Annotated, Optional

import cv2
import numpy as np
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, AsyncSessionLocal
from app.api.auth import get_current_user
from app.services.recognition import get_recognition_service
import csv
import io
from fastapi.responses import StreamingResponse
router = APIRouter()
CurrentUser = Annotated[dict, Depends(get_current_user)]
logger = logging.getLogger(__name__)


class ManualAttendance(BaseModel):
    student_id: str
    class_id: Optional[str] = None
    status: str = "present"


async def _mark_attendance(
    db: AsyncSession,
    student_id: str,
    institution_id: str,
    class_id: Optional[str],
    confidence: float,
    method: str,
) -> dict:
    """Mark attendance, avoiding duplicates for the same day."""
    today = date.today()

    check_sql = """
        SELECT id FROM attendance_logs
        WHERE student_id = :sid
          AND institution_id = :iid
          AND DATE(marked_at) = :today
    """
    params: dict = {"sid": student_id, "iid": institution_id, "today": today}

    if class_id:
        check_sql += " AND class_id = :class_id"
        params["class_id"] = uuid_lib.UUID(class_id)

    existing = (await db.execute(text(check_sql), params)).fetchone()
    if existing:
        return {"already_marked": True, "attendance_id": str(existing[0])}

    insert_params: dict = {
        "sid": student_id,
        "iid": institution_id,
        "class_id": uuid_lib.UUID(class_id) if class_id else None,
        "conf": str(round(confidence, 2)),
        "method": method,
    }

    result = await db.execute(
        text("""
            INSERT INTO attendance_logs
                (student_id, institution_id, class_id, confidence, method, status)
            VALUES (:sid, :iid, :class_id, :conf, :method, 'present')
            RETURNING id, marked_at
        """),
        insert_params,
    )
    row = result.fetchone()
    return {
        "attendance_id": str(row[0]),
        "marked_at": row[1].isoformat(),
        "already_marked": False,
    }


@router.websocket("/ws/{institution_id}")
async def attendance_websocket(
    websocket: WebSocket,
    institution_id: str,
):
    """
    WebSocket endpoint for real-time attendance.

    Client sends:  { "frame": "<base64 jpeg>", "class_id": "optional-uuid" }
    Server sends:  { "recognized": bool, "student_id": str, "name": str,
                     "confidence": float, "attendance_marked": bool, "bbox": [...] }
    """
    await websocket.accept()
    logger.info(f"WS accepted — institution: {institution_id}")

    recognition = get_recognition_service()

    # ── Open ONE db session for the lifetime of this WebSocket ──────────
    db: AsyncSession = AsyncSessionLocal()
    try:
        # ── Load face models ─────────────────────────────────────────────
        try:
            logger.info("Loading face models...")
            loaded = await recognition.load_models(db, institution_id)
            if not loaded:
                logger.warning(f"No enrolled students found for institution {institution_id}")
                await websocket.send_json({
                    "error": "No enrolled students found. Please enroll students first.",
                    "code": "no_enrollments",
                })
                # Don't close — keep alive so camera stays on; recognition will
                # return no_match until someone is enrolled.
        except Exception as e:
            logger.error(f"load_models error: {e}\n{traceback.format_exc()}")
            await websocket.send_json({"error": f"Model load failed: {str(e)}"})
            # Still keep the socket open; recognize_frame will lazy-reload

        # ── Main receive loop ─────────────────────────────────────────────
        while True:
            try:
                raw = await websocket.receive_text()
            except WebSocketDisconnect:
                logger.info("Client disconnected normally")
                break

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"error": "Invalid JSON"})
                continue

            frame_b64 = msg.get("frame")
            class_id = msg.get("class_id")

            if not frame_b64:
                await websocket.send_json({"error": "No frame provided"})
                continue

            # ── Decode frame ─────────────────────────────────────────────
            try:
                frame_bytes = base64.b64decode(frame_b64)
                nparr = np.frombuffer(frame_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            except Exception as e:
                await websocket.send_json({"error": f"Frame decode error: {e}"})
                continue

            if frame is None:
                await websocket.send_json({"error": "Invalid frame data"})
                continue

            # ── Recognise ────────────────────────────────────────────────
            try:
                result = await recognition.recognize_frame(db, institution_id, frame)
            except Exception as e:
                logger.error(f"recognize_frame error: {e}\n{traceback.format_exc()}")
                await websocket.send_json({"error": f"Recognition error: {str(e)}"})
                continue

            if result is None or not result.get("recognized"):
                bbox = result.get("bbox") if result else None
                await websocket.send_json({
                    "recognized": False,
                    "reason": result.get("reason", "no_face") if result else "no_face",
                    "bbox": [int(x) for x in bbox] if bbox else None,
                })
                continue

            # ── Mark attendance ───────────────────────────────────────────
            try:
                attendance = await _mark_attendance(
                    db=db,
                    student_id=result["student_id"],
                    institution_id=institution_id,
                    class_id=class_id,
                    confidence=result["confidence"],
                    method=result["method"],
                )
                await db.commit()
            except Exception as e:
                logger.error(f"_mark_attendance error: {e}\n{traceback.format_exc()}")
                await db.rollback()
                await websocket.send_json({"error": f"Attendance DB error: {str(e)}"})
                continue

            await websocket.send_json({
                "recognized": True,
                "student_id": result["student_id"],
                "name": result["name"],
                "confidence": result["confidence"],
                "method": result["method"],
                "bbox": [int(x) for x in result["bbox"]] if result.get("bbox") else None,
                "attendance_marked": not attendance["already_marked"],
                "already_marked": attendance["already_marked"],
            })

    except Exception as e:
        # Catches unexpected errors including SQLAlchemy cleanup errors
        logger.error(f"WS session error: {e}\n{traceback.format_exc()}")
        try:
            await websocket.send_json({"error": str(e)})
        except Exception:
            pass
    finally:
        # Close session manually — avoids the rollback-on-closed-connection crash
        try:
            await db.close()
        except Exception as e:
            logger.debug(f"Session close (ignorable): {e}")
        logger.info(f"WS closed — institution: {institution_id}")


# ── REST endpoints ───────────────────────────────────────────────────────

@router.post("/mark-manual", summary="Manually mark attendance")
async def mark_manual(
    body: ManualAttendance,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await _mark_attendance(
        db=db,
        student_id=body.student_id,
        institution_id=user["institution_id"],
        class_id=body.class_id,
        confidence=100.0,
        method="manual",
    )
    return result


@router.get("/today", summary="Get today's attendance")
async def today_attendance(
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    class_id: Optional[str] = None,
):
    sql = """
        SELECT al.id, s.full_name, s.student_code, al.marked_at,
               al.confidence, al.method, al.status, al.class_id
        FROM attendance_logs al
        JOIN students s ON s.id = al.student_id
        WHERE al.institution_id = :iid
          AND DATE(al.marked_at) = CURRENT_DATE
    """
    params: dict = {"iid": user["institution_id"]}

    if class_id:
        sql += " AND al.class_id = :class_id"
        params["class_id"] = uuid_lib.UUID(class_id)

    sql += " ORDER BY al.marked_at DESC"
    rows = (await db.execute(text(sql), params)).fetchall()

    return [
        {
            "id": str(r[0]),
            "student_name": r[1],
            "student_code": r[2],
            "marked_at": r[3].isoformat(),
            "confidence": r[4],
            "method": r[5],
            "status": r[6],
            "class_id": str(r[7]) if r[7] else None,
        }
        for r in rows
    ]


# @router.get("/report", summary="Attendance report by date range")
# async def attendance_report(
#     user: CurrentUser,
#     db: AsyncSession = Depends(get_db),
#     from_date: Optional[str] = None,
#     to_date: Optional[str] = None,
#     class_id: Optional[str] = None,
# ):
#     sql = """
#         SELECT s.full_name, s.student_code,
#                COUNT(DISTINCT DATE(al.marked_at)) AS days_present,
#                MIN(al.marked_at) AS first_seen,
#                MAX(al.marked_at) AS last_seen
#         FROM attendance_logs al
#         JOIN students s ON s.id = al.student_id
#         WHERE al.institution_id = :iid
#     """
#     params: dict = {"iid": user["institution_id"]}

#     if from_date:
#         sql += " AND DATE(al.marked_at) >= :from_date"
#         params["from_date"] = from_date

#     if to_date:
#         sql += " AND DATE(al.marked_at) <= :to_date"
#         params["to_date"] = to_date

#     if class_id:
#         sql += " AND al.class_id = :class_id"
#         params["class_id"] = uuid_lib.UUID(class_id)

#     sql += " GROUP BY s.id, s.full_name, s.student_code ORDER BY s.full_name"
#     rows = (await db.execute(text(sql), params)).fetchall()

#     return [
#         {
#             "student_name": r[0],
#             "student_code": r[1],
#             "days_present": r[2],
#             "first_seen": r[3].isoformat() if r[3] else None,
#             "last_seen": r[4].isoformat() if r[4] else None,
#         }
#         for r in rows
#     ]
# from datetime import date

# @router.get("/report", summary="Attendance report by date range")
# async def attendance_report(
#     user: CurrentUser,
#     db: AsyncSession = Depends(get_db),
#     from_date: Optional[date] = None,
#     to_date: Optional[date] = None,
#     class_id: Optional[str] = None,
# ):
#     sql = """
#         SELECT s.full_name, s.student_code,
#                COUNT(DISTINCT DATE(al.marked_at)) AS days_present,
#                MIN(al.marked_at) AS first_seen,
#                MAX(al.marked_at) AS last_seen
#         FROM attendance_logs al
#         JOIN students s ON s.id = al.student_id
#         WHERE al.institution_id = :iid
#     """
#     params: dict = {"iid": user["institution_id"]}

#     if from_date:
#         sql += " AND DATE(al.marked_at) >= :from_date"
#         params["from_date"] = from_date

#     if to_date:
#         sql += " AND DATE(al.marked_at) <= :to_date"
#         params["to_date"] = to_date

#     if class_id:
#         sql += " AND al.class_id = :class_id"
#         params["class_id"] = uuid_lib.UUID(class_id)

#     sql += " GROUP BY s.id, s.full_name, s.student_code ORDER BY s.full_name"
#     rows = (await db.execute(text(sql), params)).fetchall()

#     return [
#         {
#             "student_name": r[0],
#             "student_code": r[1],
#             "days_present": r[2],
#             "first_seen": r[3].isoformat() if r[3] else None,
#             "last_seen": r[4].isoformat() if r[4] else None,
#         }
#         for r in rows
#     ]
# import csv
# import io
# from fastapi.responses import StreamingResponse
# from datetime import date

# @router.get("/report", summary="Attendance report by date range")
# async def attendance_report(
#     user: CurrentUser,
#     db: AsyncSession = Depends(get_db),
#     from_date: Optional[date] = None,
#     to_date: Optional[date] = None,
#     class_id: Optional[str] = None,
# ):
#     sql = """
#         SELECT s.full_name, s.student_code,
#                COUNT(DISTINCT DATE(al.marked_at)) AS days_present,
#                MIN(al.marked_at) AS first_seen,
#                MAX(al.marked_at) AS last_seen
#         FROM attendance_logs al
#         JOIN students s ON s.id = al.student_id
#         WHERE al.institution_id = :iid
#     """
#     params: dict = {"iid": user["institution_id"]}

#     if from_date:
#         sql += " AND DATE(al.marked_at) >= :from_date"
#         params["from_date"] = from_date
#     if to_date:
#         sql += " AND DATE(al.marked_at) <= :to_date"
#         params["to_date"] = to_date
#     if class_id:
#         sql += " AND al.class_id = :class_id"
#         params["class_id"] = uuid_lib.UUID(class_id)

#     sql += " GROUP BY s.id, s.full_name, s.student_code ORDER BY s.full_name"
#     rows = (await db.execute(text(sql), params)).fetchall()

#     # ── Convert to CSV ───────────────────────────────
#     output = io.StringIO()
#     writer = csv.writer(output)
#     writer.writerow(["Student Name", "Student Code", "Days Present", "First Seen", "Last Seen"])
#     for r in rows:
#         writer.writerow([
#             r[0],
#             r[1],
#             r[2],
#             r[3].isoformat() if r[3] else "",
#             r[4].isoformat() if r[4] else "",
#         ])

#     output.seek(0)
#     return StreamingResponse(
#         output,
#         media_type="text/csv",
#         headers={"Content-Disposition": "attachment; filename=attendance_report.csv"}
#     )
# @router.get("/report", summary="Attendance report by date range")
# async def attendance_report(
#     user: CurrentUser,
#     db: AsyncSession = Depends(get_db),
#     from_date: Optional[date] = None,
#     to_date: Optional[date] = None,
#     class_id: Optional[str] = None,
#     format: Optional[str] = "json",
# ):
#     # ... same SQL query ...

#     rows = (await db.execute(text(sql), params)).fetchall()

#     if format == "csv":
#         output = io.StringIO()
#         writer = csv.writer(output)
#         writer.writerow(["Student Name", "Student Code", "Days Present", "First Seen", "Last Seen"])
#         for r in rows:
#             writer.writerow([
#                 r[0], r[1], r[2],
#                 r[3].isoformat() if r[3] else "",
#                 r[4].isoformat() if r[4] else "",
#             ])
#         output.seek(0)
#         return StreamingResponse(
#             output,
#             media_type="text/csv",
#             headers={"Content-Disposition": "attachment; filename=attendance_report.csv"}
#         )

#     # default JSON response
#     return [
#         {
#             "student_name": r[0],
#             "student_code": r[1],
#             "days_present": r[2],
#             "first_seen": r[3].isoformat() if r[3] else None,
#             "last_seen": r[4].isoformat() if r[4] else None,
#         }
#         for r in rows
#     ]
@router.get("/report", summary="Attendance report by date range")
async def attendance_report(
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    class_id: Optional[str] = None,
    format: Optional[str] = "json",
):
    # ── Build query ──────────────────────────────────────────────────────
    sql = """
        SELECT
            s.full_name,
            s.student_code,
            d.name                              AS department_name,
            sub.name                            AS subject_name,
            sub.code                            AS subject_code,
            COUNT(DISTINCT DATE(al.marked_at))  AS days_present,
            MIN(al.marked_at)                   AS first_seen,
            MAX(al.marked_at)                   AS last_seen
        FROM attendance_logs al
        JOIN students s ON s.id = al.student_id
        LEFT JOIN subjects sub ON sub.id = al.subject_id
        LEFT JOIN departments d ON d.id = s.department_id
        WHERE al.institution_id = :iid
    """
    params: dict = {"iid": user["institution_id"]}

    if from_date:
        sql += " AND DATE(al.marked_at) >= :from_date"
        params["from_date"] = from_date

    if to_date:
        sql += " AND DATE(al.marked_at) <= :to_date"
        params["to_date"] = to_date

    if class_id:
        sql += " AND al.subject_id = :subject_id"
        params["subject_id"] = uuid_lib.UUID(class_id)

    sql += """
        GROUP BY s.id, s.full_name, s.student_code, d.name, sub.id, sub.name, sub.code
        ORDER BY d.name, s.full_name, sub.name
    """

    # ── Execute ──────────────────────────────────────────────────────────
    rows = (await db.execute(text(sql), params)).fetchall()

    # ── CSV response ─────────────────────────────────────────────────────
    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Student Name", "Student Code", "Department",
            "Subject", "Subject Code", "Days Present", "First Seen", "Last Seen",
        ])
        for r in rows:
            writer.writerow([
                r[0], r[1], r[2] or "", r[3] or "", r[4] or "", r[5],
                r[6].isoformat() if r[6] else "",
                r[7].isoformat() if r[7] else "",
            ])
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=attendance_report.csv"}
        )

    # ── JSON response ─────────────────────────────────────────────────────
    return [
        {
            "student_name": r[0],
            "student_code": r[1],
            "department": r[2],
            "subject_name": r[3],
            "subject_code": r[4],
            "days_present": r[5],
            "first_seen": r[6].isoformat() if r[6] else None,
            "last_seen": r[7].isoformat() if r[7] else None,
        }
        for r in rows
    ]
    
    
@router.get("/report/department", summary="Attendance analysis by department")
async def department_attendance_report(
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    department_id: Optional[str] = None,
    format: Optional[str] = "json",
):
    # ── Department-level summary ─────────────────────────────────────────
    dept_sql = """
        SELECT
            d.id                                        AS dept_id,
            d.name                                      AS dept_name,
            d.code                                      AS dept_code,
            COUNT(DISTINCT s.id)                        AS total_students,
            COUNT(DISTINCT sub.id)                      AS total_subjects,
            COUNT(DISTINCT al.id)                       AS total_attendance_records,
            COUNT(DISTINCT DATE(al.marked_at))          AS active_days,
            ROUND(
                COUNT(DISTINCT al.id)::numeric /
                NULLIF(COUNT(DISTINCT s.id) * COUNT(DISTINCT sub.id), 0), 2
            )                                           AS avg_attendance_per_student
        FROM departments d
        LEFT JOIN students s       ON s.department_id = d.id
        LEFT JOIN subjects sub     ON sub.department_id = d.id
        LEFT JOIN attendance_logs al
               ON al.student_id = s.id
              AND al.institution_id = :iid
        WHERE d.institution_id = :iid
    """
    dept_params: dict = {"iid": user["institution_id"]}

    if from_date:
        dept_sql += " AND DATE(al.marked_at) >= :from_date"
        dept_params["from_date"] = from_date

    if to_date:
        dept_sql += " AND DATE(al.marked_at) <= :to_date"
        dept_params["to_date"] = to_date

    if department_id:
        dept_sql += " AND d.id = :dept_id"
        dept_params["dept_id"] = uuid_lib.UUID(department_id)

    dept_sql += " GROUP BY d.id, d.name, d.code ORDER BY d.name"

    dept_rows = (await db.execute(text(dept_sql), dept_params)).fetchall()

    # ── Per-subject breakdown inside each department ──────────────────────
    sub_sql = """
        SELECT
            s.department_id                             AS dept_id,
            sub.id                                      AS subject_id,
            sub.name                                    AS subject_name,
            sub.code                                    AS subject_code,
            COUNT(DISTINCT al.student_id)               AS students_attended,
            COUNT(DISTINCT al.id)                       AS total_records,
            COUNT(DISTINCT DATE(al.marked_at))          AS active_days
        FROM attendance_logs al
        JOIN students s    ON s.id = al.student_id
        JOIN subjects sub  ON sub.id = al.subject_id
        WHERE al.institution_id = :iid
    """
    sub_params: dict = {"iid": user["institution_id"]}

    if from_date:
        sub_sql += " AND DATE(al.marked_at) >= :from_date"
        sub_params["from_date"] = from_date

    if to_date:
        sub_sql += " AND DATE(al.marked_at) <= :to_date"
        sub_params["to_date"] = to_date

    if department_id:
        sub_sql += " AND s.department_id = :dept_id"
        sub_params["dept_id"] = uuid_lib.UUID(department_id)

    sub_sql += " GROUP BY s.department_id, sub.id, sub.name, sub.code ORDER BY sub.name"

    sub_rows = (await db.execute(text(sub_sql), sub_params)).fetchall()

    # ── Group subjects under their department ────────────────────────────
    subjects_by_dept: dict = {}
    for r in sub_rows:
        dept_id_key = str(r[0])
        if dept_id_key not in subjects_by_dept:
            subjects_by_dept[dept_id_key] = []
        subjects_by_dept[dept_id_key].append({
            "subject_id": str(r[1]),
            "subject_name": r[2],
            "subject_code": r[3],
            "students_attended": r[4],
            "total_records": r[5],
            "active_days": r[6],
        })

    # ── CSV response ─────────────────────────────────────────────────────
    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Department", "Dept Code", "Total Students", "Total Subjects",
            "Subject Name", "Subject Code", "Students Attended",
            "Total Records", "Active Days",
        ])
        for dr in dept_rows:
            dept_id_key = str(dr[0])
            dept_subjects = subjects_by_dept.get(dept_id_key, [])
            if dept_subjects:
                for sub in dept_subjects:
                    writer.writerow([
                        dr[1], dr[2] or "", dr[3], dr[4],
                        sub["subject_name"], sub["subject_code"] or "",
                        sub["students_attended"], sub["total_records"], sub["active_days"],
                    ])
            else:
                # Department with no attendance yet
                writer.writerow([dr[1], dr[2] or "", dr[3], dr[4], "", "", 0, 0, 0])

        output.seek(0)
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=department_report.csv"}
        )

    # ── JSON response ─────────────────────────────────────────────────────
    return [
        {
            "department_id": str(dr[0]),
            "department_name": dr[1],
            "department_code": dr[2],
            "total_students": dr[3],
            "total_subjects": dr[4],
            "total_attendance_records": dr[5],
            "active_days": dr[6],
            "avg_attendance_per_student": float(dr[7]) if dr[7] else 0.0,
            "subjects": subjects_by_dept.get(str(dr[0]), []),
        }
        for dr in dept_rows
    ]