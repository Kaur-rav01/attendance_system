"""models.py — SQLAlchemy ORM models."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, LargeBinary, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


def _now():
    return datetime.now(timezone.utc)


class Institution(Base):
    __tablename__ = "institutions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False)
    code = Column(Text, nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), default=_now)

    students = relationship("Student", back_populates="institution")
    users = relationship("User", back_populates="institution")
    classes = relationship("Class", back_populates="institution")


class Student(Base):
    __tablename__ = "students"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    institution_id = Column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
    )
    student_code = Column(Text, nullable=False)
    full_name = Column(Text, nullable=False)
    email = Column(Text)
    phone = Column(Text)
    consent_given = Column(Boolean, default=False, nullable=False)
    consent_date = Column(DateTime(timezone=True))
    is_enrolled = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now)

    institution = relationship("Institution", back_populates="students")
    face_vector = relationship("FaceVector", back_populates="student", uselist=False)
    attendance_logs = relationship("AttendanceLog", back_populates="student")


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    institution_id = Column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
    )
    email = Column(Text, nullable=False, unique=True)
    hashed_password = Column(Text, nullable=False)
    full_name = Column(Text, nullable=False)
    role = Column(Text, nullable=False)   # admin | teacher
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now)

    institution = relationship("Institution", back_populates="users")


class Class(Base):
    __tablename__ = "classes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    institution_id = Column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
    )
    name = Column(Text, nullable=False)
    code = Column(Text, nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), default=_now)

    institution = relationship("Institution", back_populates="classes")
    attendance_logs = relationship("AttendanceLog", back_populates="class_ref")


class FaceVector(Base):
    __tablename__ = "face_vectors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    institution_id = Column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
    )
    cnn_vector = Column(Text)              # pgvector-style string "[0.1, 0.2, ...]"
    lbph_histogram = Column(LargeBinary)   # AES-256-GCM encrypted bytes
    lbph_label = Column(Integer, nullable=False)
    face_image = Column(LargeBinary)       # encrypted raw 200x200 grayscale face for LBPH retraining
    model_version = Column(Text, default="v1")
    created_at = Column(DateTime(timezone=True), default=_now)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    student = relationship("Student", back_populates="face_vector")


class AttendanceLog(Base):
    __tablename__ = "attendance_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
    )
    class_id = Column(
        UUID(as_uuid=True),
        ForeignKey("classes.id", ondelete="SET NULL"),
        nullable=True,
    )
    institution_id = Column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
    )
    marked_at = Column(DateTime(timezone=True), default=_now)
    confidence = Column(Text)
    method = Column(Text)    # hybrid | cnn_only | lbph_only | cnn_override | manual
    status = Column(Text, default="present")   # present | late | absent

    student = relationship("Student", back_populates="attendance_logs")
    class_ref = relationship("Class", back_populates="attendance_logs")