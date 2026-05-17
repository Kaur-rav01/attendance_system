"""setup.py — Run once to create admin user and initial data."""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy import text
from app.core.database import AsyncSessionLocal
from app.api.auth import hash_password


async def setup():
    print("=== AI Attendance System Setup ===\n")

    email = input("Admin email [admin@college.com]: ").strip() or "admin@college.com"
    password = input("Admin password [admin123]: ").strip() or "admin123"
    full_name = input("Admin name [Admin User]: ").strip() or "Admin User"
    inst_name = input("Institution name [My College]: ").strip() or "My College"
    inst_code = input("Institution code [COLLEGE001]: ").strip() or "COLLEGE001"

    async with AsyncSessionLocal() as db:
        # Check if already exists
        existing = (await db.execute(
            text("SELECT id FROM institutions WHERE code = :code"),
            {"code": inst_code},
        )).fetchone()

        if existing:
            print(f"\n⚠ Institution '{inst_code}' already exists.")
            inst_id = str(existing[0])
        else:
            inst_id = (await db.execute(
                text("INSERT INTO institutions (name, code) VALUES (:name, :code) RETURNING id"),
                {"name": inst_name, "code": inst_code},
            )).scalar()
            print(f"✓ Institution created: {inst_id}")

        # Check admin
        existing_user = (await db.execute(
            text("SELECT id FROM users WHERE email = :email"),
            {"email": email},
        )).fetchone()

        if existing_user:
            print(f"⚠ User '{email}' already exists.")
        else:
            await db.execute(
                text("""
                    INSERT INTO users (institution_id, email, hashed_password, full_name, role)
                    VALUES (:iid, :email, :pwd, :name, 'admin')
                """),
                {"iid": inst_id, "email": email, "pwd": hash_password(password), "name": full_name},
            )
            print(f"✓ Admin user created: {email}")

        await db.commit()

    print(f"\n✅ Setup complete!")
    print(f"   Login: {email} / {password}")
    print(f"   Start server: python -m uvicorn app.main:app --reload")
    print(f"   Open: http://127.0.0.1:8000")


if __name__ == "__main__":
    asyncio.run(setup())
