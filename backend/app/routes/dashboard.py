"""
Dashboard route — GET /dashboard
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from collections import Counter

from app.core.database import get_db
from app.models.models import User, Video, FrameResult
from app.schemas.schemas import DashboardOut
from app.services.auth_service import get_current_user

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Return overview stats and recent videos for the authenticated teacher."""
    # SQL aggregates — avoid loading all rows into Python
    status_counts = (
        db.query(Video.status, func.count(Video.id).label("cnt"))
        .filter(Video.teacher_id == teacher.id)
        .group_by(Video.status)
        .all()
    )
    counts = {row.status: row.cnt for row in status_counts}
    total = sum(counts.values())

    total_frames = (
        db.query(func.sum(Video.processed_frames))
        .filter(Video.teacher_id == teacher.id)
        .scalar() or 0
    )

    recent_videos = (
        db.query(Video)
        .filter(Video.teacher_id == teacher.id)
        .order_by(Video.upload_time.desc())
        .limit(10)
        .all()
    )

    # Behavior distribution — limit to top 5
    behaviors = (
        db.query(FrameResult.behavior)
        .join(Video, FrameResult.video_id == Video.id)
        .filter(Video.teacher_id == teacher.id)
        .all()
    )
    top_behaviors = dict(Counter(b.behavior for b in behaviors).most_common(5))

    return DashboardOut(
        stats={
            "total_videos":      total,
            "completed_videos":  counts.get("completed", 0),
            "processing_videos": counts.get("processing", 0),
            "pending_videos":    counts.get("pending", 0),
            "failed_videos":     counts.get("failed", 0),
            "total_analyses":    total_frames,
        },
        recent_videos=recent_videos,
        top_behaviors=top_behaviors,
    )

