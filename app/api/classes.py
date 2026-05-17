"""classes.py — Class management."""

from typing import Annotated, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.auth import get_current_user

router = APIRouter()
CurrentUser = Annotated[dict, Depends(get_current_user)]


class ClassCreate(BaseModel):
    name: str
    code: str
    teacher_id: Optional[str] = None


@router.get("/", summary="List classes")
async def list_classes(user: CurrentUser, db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        text("SELECT id, name, code, teacher_id FROM classes WHERE institution_id = :iid ORDER BY name"),
        {"iid": user["institution_id"]},
    )).fetchall()
    return [{"id": str(r[0]), "name": r[1], "code": r[2], "teacher_id": str(r[3]) if r[3] else None} for r in rows]


@router.post("/", summary="Create class")
async def create_class(data: ClassCreate, user: CurrentUser, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("INSERT INTO classes (institution_id, name, code, teacher_id) VALUES (:iid, :name, :code, :tid) RETURNING id"),
        {"iid": user["institution_id"], "name": data.name, "code": data.code, "tid": data.teacher_id},
    )
    return {"class_id": str(result.scalar()), "message": "Class created"}
