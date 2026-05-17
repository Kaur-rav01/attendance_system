"""auth.py — JWT authentication."""

from datetime import datetime, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db

settings = get_settings()
router = APIRouter()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: AsyncSession = Depends(get_db),
) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    row = (await db.execute(
        text("SELECT id, email, role, institution_id, is_active FROM users WHERE id = :uid"),
        {"uid": user_id},
    )).fetchone()

    if not row or not row[4]:
        raise credentials_exception

    return {
        "id": str(row[0]),
        "email": row[1],
        "role": row[2],
        "institution_id": str(row[3]),
    }


@router.post("/token", summary="Login and get JWT token")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(
        text("SELECT id, hashed_password, role, institution_id FROM users WHERE email = :email AND is_active = true"),
        {"email": form_data.username},
    )).fetchone()

    if not row or not verify_password(form_data.password, row[1]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    token = create_access_token({
        "sub": str(row[0]),
        "role": row[2],
        "institution_id": str(row[3]),
    })
    return {"access_token": token, "token_type": "bearer", "role": row[2]}


@router.post("/register-admin", summary="Register first admin (run once)")
async def register_admin(
    email: str,
    password: str,
    full_name: str,
    institution_name: str,
    institution_code: str,
    db: AsyncSession = Depends(get_db),
):
    # Create institution
    inst = (await db.execute(
        text("INSERT INTO institutions (name, code) VALUES (:name, :code) RETURNING id"),
        {"name": institution_name, "code": institution_code},
    )).scalar()

    # Create admin user
    await db.execute(
        text("""
            INSERT INTO users (institution_id, email, hashed_password, full_name, role)
            VALUES (:iid, :email, :pwd, :name, 'admin')
        """),
        {"iid": inst, "email": email, "pwd": hash_password(password), "name": full_name},
    )

    return {"message": "Admin registered", "institution_id": str(inst)}
