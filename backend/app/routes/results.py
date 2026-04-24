"""
Results routes:
  GET /results/{video_id}
  GET /engagement-summary/{video_id}
  GET /student-results/{video_id}
"""
from collections import Counter
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import User, Video, FrameResult, StudentTrackResult
from app.schemas.schemas import VideoResultsOut, EngagementSummaryOut, FrameResultOut, StudentTrackResultOut
from app.services.auth_service import get_current_user

POSITIVE_BEHAVIORS = {"Attentive"}

router = APIRouter(tags=["Results"])


def _get_video_or_404(video_id: str, teacher: User, db: Session) -> Video:
    video = db.query(Video).filter(
        Video.id == video_id,
        Video.teacher_id == teacher.id,
    ).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    if video.status != "completed":
        raise HTTPException(status_code=400, detail=f"Video analysis is {video.status}, not completed")
    return video


@router.get("/results/{video_id}", response_model=VideoResultsOut)
def get_results(
    video_id: str,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Return all per-frame analysis results for a completed video."""
    video = _get_video_or_404(video_id, teacher, db)
    frames = (
        db.query(FrameResult)
        .filter(FrameResult.video_id == video_id)
        .order_by(FrameResult.frame_number)
        .all()
    )
    return VideoResultsOut(
        video_id=video.id,
        filename=video.original_filename,
        status=video.status,
        total_frames_analyzed=len(frames),
        duration_seconds=video.duration_seconds,
        results=[FrameResultOut.model_validate(f) for f in frames],
    )


@router.get("/engagement-summary/{video_id}", response_model=EngagementSummaryOut)
def engagement_summary(
    video_id: str,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Return aggregated engagement metrics and charts data for a completed video."""
    video = _get_video_or_404(video_id, teacher, db)
    frames = (
        db.query(FrameResult)
        .filter(FrameResult.video_id == video_id)
        .order_by(FrameResult.frame_number)
        .all()
    )
    if not frames:
        raise HTTPException(status_code=404, detail="No analysis results found for this video")

    # Per-student records are the ground truth for engagement scores.
    # avg_confidence is a continuous 0-1 score per student, unaffected by
    # state-machine startup delays (unlike attentive_frames/total_frames).
    student_records = (
        db.query(StudentTrackResult)
        .filter(StudentTrackResult.video_id == video_id)
        .all()
    )

    if student_records:
        # Filter out ghost tracks that only existed for a few frames —
        # they skew the overall score and clutter the breakdown.
        # A real student must appear in at least 5 sampled frames.
        MIN_FRAMES = 5
        valid_records = [r for r in student_records if r.total_frames >= MIN_FRAMES]
        if not valid_records:
            valid_records = student_records  # fallback: keep all if all are short

        # Overall = mean of per-student continuous attention scores
        overall = round(
            sum(r.avg_confidence for r in valid_records) / len(valid_records), 4
        )
        # Behavior distribution: fraction of students per dominant label
        dom_counts = Counter(r.dominant_behavior for r in valid_records)
        total_students = len(valid_records)
        dist = {label: round(dom_counts.get(label, 0) / total_students, 4) for label in ["Attentive", "Distracted", "Sleeping"]}
        dominant = dom_counts.most_common(1)[0][0]
    else:
        # Fallback if no student records (edge case)
        active_frames = [f for f in frames if f.student_count > 0]
        scored_frames = active_frames if active_frames else frames
        dist_raw = Counter(f.behavior for f in scored_frames)
        dominant = dist_raw.most_common(1)[0][0]
        attentive_count = sum(1 for f in scored_frames if f.behavior in POSITIVE_BEHAVIORS)
        overall = round(attentive_count / len(scored_frames), 4)
        dist = dict(dist_raw)

    # Timeline stays per-frame for the chart
    active_frames = [f for f in frames if f.student_count > 0]
    scored_frames = active_frames if active_frames else frames

    scores = [round(f.confidence, 4) for f in scored_frames]

    timeline = [
        {"timestamp": f.timestamp_ms / 1000, "behavior": f.behavior, "confidence": round(f.confidence, 4)}
        for f in scored_frames
    ]
    engagement_over_time = [
        {"timestamp": f.timestamp_ms / 1000, "score": round(s, 4)}
        for f, s in zip(scored_frames, scores)
    ]

    return EngagementSummaryOut(
        video_id=video.id,
        overall_engagement_score=overall,
        dominant_behavior=dominant,
        behavior_distribution=dict(dist),
        timeline=timeline,
        engagement_over_time=engagement_over_time,
    )


@router.get("/student-results/{video_id}", response_model=List[StudentTrackResultOut])
def get_student_results(
    video_id: str,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Return per-student (DeepSORT track) attention summaries for a completed video."""
    video = _get_video_or_404(video_id, teacher, db)
    all_records = (
        db.query(StudentTrackResult)
        .filter(StudentTrackResult.video_id == video_id)
        .order_by(StudentTrackResult.track_id)
        .all()
    )
    # Filter ghost tracks — require at least 5 sampled frames to be a real student
    MIN_FRAMES = 5
    records = [r for r in all_records if r.total_frames >= MIN_FRAMES]
    if not records:
        records = all_records  # fallback: show all if all are short
    out = []
    for r in records:
        # Use avg_confidence (continuous 0-1 gaze score) as the attention percentage.
        # This avoids inflation from state-machine startup delay (attentive_frames
        # counts the delay window as "attentive" even when the student isn't looking).
        att_pct = round(r.avg_confidence * 100, 1)
        photo_url = f"/student-photos/{video_id}/student_{r.track_id}.jpg" if r.photo_path else None
        out.append(StudentTrackResultOut(
            id                 = r.id,
            video_id           = r.video_id,
            track_id           = r.track_id,
            total_frames       = r.total_frames,
            attentive_frames   = r.attentive_frames,
            sleeping_frames    = r.sleeping_frames,
            distraction_events = r.distraction_events,
            avg_confidence     = round(r.avg_confidence, 3),
            dominant_behavior  = r.dominant_behavior,
            attention_pct      = att_pct,
            photo_url          = photo_url,
        ))
    return out

