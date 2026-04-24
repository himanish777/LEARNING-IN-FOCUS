"""
FastAPI application entry point.
"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.routes import auth, dashboard, videos, results, students, admin

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads"
STUDENT_PHOTOS_DIR = UPLOAD_DIR / "student_photos"
# Create at import time so StaticFiles mount succeeds even on first run
STUDENT_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    STUDENT_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description="AI-powered classroom behavior analysis platform",
    lifespan=lifespan,
)

# ─── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ─────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(dashboard.router)
app.include_router(videos.router)
app.include_router(results.router)
app.include_router(students.router)

# ─── Static files ─────────────────────────────────────────────────────────────
app.mount("/student-photos", StaticFiles(directory=str(STUDENT_PHOTOS_DIR)), name="student-photos")


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": "2.0.0"}

