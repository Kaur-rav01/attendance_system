"""students.py — Student management & face enrollment."""

import os
import shutil
import tempfile
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.auth import get_current_user
from app.services.enrollment import enrollment_service
from app.services.recognition import get_recognition_service

router = APIRouter()
CurrentUser = Annotated[dict, Depends(get_current_user)]


class StudentCreate(BaseModel):
    student_code: str
    full_name: str
    email: str | None = None
    phone: str | None = None


class ConsentRequest(BaseModel):
    student_id: str
    consent_given: bool


@router.post("/", summary="Create student record")
async def create_student(
    data: StudentCreate,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            INSERT INTO students (institution_id, student_code, full_name, email, phone)
            VALUES (:iid, :code, :name, :email, :phone)
            RETURNING id
        """),
        {"iid": user["institution_id"], "code": data.student_code,
         "name": data.full_name, "email": data.email, "phone": data.phone},
    )
    student_id = result.scalar()
    return {"student_id": str(student_id), "message": "Student created. Collect consent before enrollment."}


@router.post("/consent", summary="Record biometric consent")
async def record_consent(
    body: ConsentRequest,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        text("UPDATE students SET consent_given = :c, consent_date = now() WHERE id = :sid AND institution_id = :iid"),
        {"c": body.consent_given, "sid": body.student_id, "iid": user["institution_id"]},
    )
    return {"message": "Consent recorded"}


@router.post("/{student_id}/enroll", summary="Enroll student face photos (3-10 images)")
async def enroll_student(
    student_id: str,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    images: list[UploadFile] = File(..., description="3-10 face photos"),
):
    if len(images) < 3:
        raise HTTPException(status_code=400, detail="At least 3 images required")
    if len(images) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 images allowed")

    tmpdir = tempfile.mkdtemp()
    paths = []
    try:
        for img in images:
            if not img.content_type or not img.content_type.startswith("image/"):
                raise HTTPException(status_code=400, detail=f"{img.filename} is not an image")
            dest = os.path.join(tmpdir, img.filename or f"{len(paths)}.jpg")
            with open(dest, "wb") as f:
                shutil.copyfileobj(img.file, f)
            paths.append(dest)

        result = await enrollment_service.enroll_student(
            db=db,
            student_id=student_id,
            institution_id=user["institution_id"],
            image_paths=paths,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    if not result["success"]:
        raise HTTPException(status_code=422, detail={"message": "Enrollment failed", "errors": result["errors"]})

    # Invalidate recognition cache so new student is picked up immediately
    get_recognition_service().invalidate_cache()

    return result


@router.get("/", summary="List all students")
async def list_students(
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(
        text("""
            SELECT id, student_code, full_name, email, is_enrolled, consent_given, created_at
            FROM students WHERE institution_id = :iid ORDER BY full_name
        """),
        {"iid": user["institution_id"]},
    )).fetchall()

    return [
        {
            "id": str(r[0]),
            "student_code": r[1],
            "full_name": r[2],
            "email": r[3],
            "is_enrolled": r[4],
            "consent_given": r[5],
            "created_at": r[6].isoformat(),
        }
        for r in rows
    ]


@router.delete("/{student_id}", summary="Delete student and their face data")
async def delete_student(
    student_id: str,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        text("DELETE FROM students WHERE id = :sid AND institution_id = :iid"),
        {"sid": student_id, "iid": user["institution_id"]},
    )
    get_recognition_service().invalidate_cache()
    return {"message": "Student deleted"}
