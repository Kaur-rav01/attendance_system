"""departments.py — CRUD for departments and subjects."""

import uuid as uuid_lib
from typing import Annotated, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.auth import get_current_user

router = APIRouter()
CurrentUser = Annotated[dict, Depends(get_current_user)]


# ── Pydantic models ──────────────────────────────────────────────────────

class DepartmentCreate(BaseModel):
    name: str
    code: Optional[str] = None

class SubjectCreate(BaseModel):
    name: str
    code: Optional[str] = None
    department_id: str


# ── Departments ──────────────────────────────────────────────────────────

@router.get("/", summary="List all departments")
async def list_departments(user: CurrentUser, db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(text("""
        SELECT id, name, code, created_at,
               (SELECT COUNT(*) FROM students s WHERE s.department_id = d.id) AS student_count,
               (SELECT COUNT(*) FROM subjects sub WHERE sub.department_id = d.id) AS subject_count
        FROM departments d
        WHERE institution_id = :iid
        ORDER BY name
    """), {"iid": user["institution_id"]})).fetchall()

    return [
        {
            "id": str(r[0]),
            "name": r[1],
            "code": r[2],
            "created_at": r[3].isoformat(),
            "student_count": r[4],
            "subject_count": r[5],
        }
        for r in rows
    ]


@router.post("/", summary="Create a department")
async def create_department(
    body: DepartmentCreate,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(text("""
        INSERT INTO departments (institution_id, name, code)
        VALUES (:iid, :name, :code)
        RETURNING id, name, code, created_at
    """), {
        "iid": user["institution_id"],
        "name": body.name,
        "code": body.code,
    })).fetchone()
    await db.commit()
    return {"id": str(row[0]), "name": row[1], "code": row[2], "created_at": row[3].isoformat()}


@router.delete("/{department_id}", summary="Delete a department")
async def delete_department(
    department_id: str,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    await db.execute(text("""
        DELETE FROM departments WHERE id = :id AND institution_id = :iid
    """), {"id": uuid_lib.UUID(department_id), "iid": user["institution_id"]})
    await db.commit()
    return {"deleted": True}


# ── Subjects ─────────────────────────────────────────────────────────────

@router.get("/subjects", summary="List all subjects")
async def list_subjects(
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    department_id: Optional[str] = None,
):
    sql = """
        SELECT sub.id, sub.name, sub.code, sub.department_id, d.name AS dept_name, sub.created_at
        FROM subjects sub
        LEFT JOIN departments d ON d.id = sub.department_id
        WHERE sub.institution_id = :iid
    """
    params: dict = {"iid": user["institution_id"]}

    if department_id:
        sql += " AND sub.department_id = :dept_id"
        params["dept_id"] = uuid_lib.UUID(department_id)

    sql += " ORDER BY d.name, sub.name"
    rows = (await db.execute(text(sql), params)).fetchall()

    return [
        {
            "id": str(r[0]),
            "name": r[1],
            "code": r[2],
            "department_id": str(r[3]) if r[3] else None,
            "department_name": r[4],
            "created_at": r[5].isoformat(),
        }
        for r in rows
    ]


@router.post("/subjects", summary="Create a subject")
async def create_subject(
    body: SubjectCreate,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(text("""
        INSERT INTO subjects (institution_id, department_id, name, code)
        VALUES (:iid, :dept_id, :name, :code)
        RETURNING id, name, code, department_id, created_at
    """), {
        "iid": user["institution_id"],
        "dept_id": uuid_lib.UUID(body.department_id),
        "name": body.name,
        "code": body.code,
    })).fetchone()
    await db.commit()
    return {
        "id": str(row[0]), "name": row[1], "code": row[2],
        "department_id": str(row[3]), "created_at": row[4].isoformat(),
    }


@router.delete("/subjects/{subject_id}", summary="Delete a subject")
async def delete_subject(
    subject_id: str,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    await db.execute(text("""
        DELETE FROM subjects WHERE id = :id AND institution_id = :iid
    """), {"id": uuid_lib.UUID(subject_id), "iid": user["institution_id"]})
    await db.commit()
    return {"deleted": True}