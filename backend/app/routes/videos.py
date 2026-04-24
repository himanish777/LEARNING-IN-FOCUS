"""
Video routes:
  POST /upload-video
  POST /process-video/{video_id}
  GET  /video-status/{video_id}
  GET  /videos
  GET  /result-video/{video_id}
"""
import os
from pathlib import Path
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import User, Video
from app.schemas.schemas import VideoOut, VideoStatusOut
from app.services.auth_service import get_current_user
from app.services.processing_service import run_processing, _get_step

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".mpeg", ".mpg"}
MAX_SIZE_MB = 500

router = APIRouter(tags=["Videos"])


@router.post("/upload-video", response_model=VideoOut, status_code=201)
async def upload_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Upload a classroom video. Returns video record with status=pending."""
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {suffix}")

    # Save to disk, enforcing size limit in-memory (no per-chunk stat() syscall)
    dest = UPLOAD_DIR / f"{teacher.id}_{os.urandom(6).hex()}{suffix}"
    bytes_written = 0
    try:
        with dest.open("wb") as f:
            while chunk := await file.read(1024 * 1024):  # 1 MB chunks
                bytes_written += len(chunk)
                if bytes_written > MAX_SIZE_MB * 1024 * 1024:
                    dest.unlink(missing_ok=True)
                    raise HTTPException(status_code=413, detail=f"File exceeds {MAX_SIZE_MB} MB")
                f.write(chunk)
    except HTTPException:
        raise
    except Exception as e:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {e}")

    video = Video(
        teacher_id=teacher.id,
        original_filename=file.filename or dest.name,
        file_path=str(dest),
        status="pending",
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    return video


@router.post("/process-video/{video_id}")
def process_video(
    video_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Kick off background AI processing for a video."""
    video = db.query(Video).filter(
        Video.id == video_id,
        Video.teacher_id == teacher.id,
    ).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    if video.status in ("processing", "completed"):
        raise HTTPException(status_code=400, detail=f"Video is already {video.status}")

    background_tasks.add_task(run_processing, video_id)
    return {"message": "Processing started", "video_id": video_id}


@router.get("/video-status/{video_id}", response_model=VideoStatusOut)
def video_status(
    video_id: str,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Poll processing progress for a video."""
    video = db.query(Video).filter(
        Video.id == video_id,
        Video.teacher_id == teacher.id,
    ).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    total     = video.total_frames or 0
    processed = video.processed_frames or 0
    progress  = int((processed / total * 100) if total > 0 else 0)
    if video.status == "completed":
        progress = 100
    elif video.status == "pending":
        progress = 0

    return VideoStatusOut(
        id=video.id,
        status=video.status,
        progress=progress,
        total_frames=video.total_frames,
        processed_frames=processed,
        current_step=_get_step(progress) if video.status == "processing" else video.status.capitalize(),
    )


@router.get("/result-video/{video_id}")
def download_result_video(
    video_id: str,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Stream the annotated results video for a completed video."""
    video = db.query(Video).filter(
        Video.id == video_id,
        Video.teacher_id == teacher.id,
    ).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    if video.status != "completed":
        raise HTTPException(status_code=400, detail="Video processing not completed")
    if not video.result_video_path or not Path(video.result_video_path).exists():
        raise HTTPException(status_code=404, detail="Result video not available")

    return FileResponse(
        path=video.result_video_path,
        media_type="video/mp4",
        filename=f"result_{video.original_filename}",
    )


@router.get("/videos", response_model=list[VideoOut])
def list_videos(
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """List all videos for the authenticated teacher."""
    return (
        db.query(Video)
        .filter(Video.teacher_id == teacher.id)
        .order_by(Video.upload_time.desc())
        .all()
    )
