"""
Video Processing Service
────────────────────────────────────────────────────────────────────────────
Orchestrates the full pipeline for a video:
  1. Mark video as "processing"
  2. Call analyze_video() in app/ai/model_runner.py  ← plug your model there
  3. Persist each FrameResult to the database
  4. Mark video as "completed" (or "failed" on error)

To add your model: edit  backend/app/ai/model_runner.py  only.
This file does NOT need to change.
"""
import json
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.models import Video, FrameResult, StudentTrackResult
from app.ai.model_runner import analyze_video

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

# ─── Processing Steps (shown in the UI progress bar) ─────────────────────────
STEPS = [
    "Extracting Frames",
    "Detecting Students (YOLO)",
    "Classifying Behavior (Swin)",
    "Saving Results",
]


def _get_step(progress: int) -> str:
    if progress < 10:
        return STEPS[0]
    elif progress < 50:
        return STEPS[1]
    elif progress < 90:
        return STEPS[2]
    else:
        return STEPS[3]


# ─── Main Service ─────────────────────────────────────────────────────────────

def run_processing(video_id: str) -> None:
    """
    Background task — runs the full pipeline for a video.
    Creates its own DB session (runs outside the request context).

    The actual inference is done by analyze_video() in app/ai/model_runner.py.
    Replace that function to plug in your model — no changes needed here.
    """
    db: Session = SessionLocal()
    try:
        video: Video | None = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            return

        # Mark as processing
        video.status = "processing"
        video.processed_frames = 0
        db.commit()

        # ── Call the model (or its stub) ──────────────────────────────────────
        # Build output path for annotated results video
        results_dir = UPLOAD_DIR / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        output_video_path = str(results_dir / f"{video_id}_result.mp4")

        predictions, student_summaries, result_video_path = analyze_video(
            video.file_path,
            output_video_path=output_video_path,
        )

        total = len(predictions)
        video.total_frames     = total
        video.duration_seconds = float(total)   # 1 prediction/s by default
        db.commit()

        # ── Persist per-frame results ─────────────────────────────────────────
        for idx, pred in enumerate(predictions):
            result = FrameResult(
                video_id      = video_id,
                frame_number  = pred.frame_number,
                timestamp_ms  = pred.timestamp_ms,
                behavior      = pred.behavior,
                confidence    = pred.confidence,
                student_count = pred.student_count,
                bbox_data     = json.dumps(pred.bbox_data),
                raw_output    = json.dumps(pred.all_scores),
            )
            db.add(result)
            video.processed_frames = idx + 1
            db.commit()

        # ── Persist per-student summaries + save face photos ─────────────────
        photos_dir = UPLOAD_DIR / "student_photos" / video_id
        photos_dir.mkdir(parents=True, exist_ok=True)

        for summary in student_summaries:
            photo_path_str = None
            if summary.face_crop_jpeg is not None:
                photo_file = photos_dir / f"student_{summary.track_id}.jpg"
                photo_file.write_bytes(summary.face_crop_jpeg)
                photo_path_str = str(photo_file)

            student_record = StudentTrackResult(
                video_id           = video_id,
                track_id           = summary.track_id,
                total_frames       = summary.total_frames,
                attentive_frames   = summary.attentive_frames,
                sleeping_frames    = summary.sleeping_frames,
                distraction_events = summary.distraction_events,
                avg_confidence     = summary.avg_confidence,
                dominant_behavior  = summary.dominant_behavior,
                photo_path         = photo_path_str,
            )
            db.add(student_record)
        db.commit()

        # ── Done ──────────────────────────────────────────────────────────────
        video.status          = "completed"
        video.completed_at    = datetime.utcnow()
        if result_video_path:
            video.result_video_path = result_video_path
        db.commit()

    except Exception as exc:
        db.rollback()
        try:
            video = db.query(Video).filter(Video.id == video_id).first()
            if video:
                video.status        = "failed"
                video.error_message = str(exc)
                db.commit()
        except Exception:
            pass
    finally:
        db.close()
