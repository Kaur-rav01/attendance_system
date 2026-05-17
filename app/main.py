"""main.py — FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.core.config import get_settings
from app.api import auth, students, attendance, classes, departments

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"✓ AI Attendance System started | env={settings.app_env}")
    yield
    print("Shutting down...")


app = FastAPI(
    title="AI Face Attendance System",
    description="Real-time face recognition attendance with encrypted biometric vectors",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(students.router, prefix="/api/v1/students", tags=["Students"])
app.include_router(attendance.router, prefix="/api/v1/attendance", tags=["Attendance"])

app.include_router(
    departments.router,
    prefix="/api/v1/departments",
    tags=["Departments"],
)
app.include_router(classes.router, prefix="/api/v1/classes", tags=["Classes"])

# Serve frontend
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0.0"}
