"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ─── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    teacher: UserOut


# ─── Video ────────────────────────────────────────────────────────────────────

class VideoOut(BaseModel):
    id: str
    original_filename: str
    status: str
    total_frames: Optional[int] = None
    processed_frames: int = 0
    duration_seconds: Optional[float] = None
    upload_time: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class VideoStatusOut(BaseModel):
    id: str
    status: str
    progress: int = 0              # 0-100
    total_frames: Optional[int] = None
    processed_frames: int = 0
    current_step: str = ""


# ─── Frame Result ─────────────────────────────────────────────────────────────

class FrameResultOut(BaseModel):
    id: str
    frame_number: int
    timestamp_ms: float
    behavior: str
    confidence: float
    student_count: int

    class Config:
        from_attributes = True


# ─── Results & Summary ────────────────────────────────────────────────────────

class VideoResultsOut(BaseModel):
    video_id: str
    filename: str
    status: str
    total_frames_analyzed: int
    duration_seconds: Optional[float]
    results: List[FrameResultOut]


class EngagementSummaryOut(BaseModel):
    video_id: str
    overall_engagement_score: float
    dominant_behavior: str
    behavior_distribution: dict
    timeline: List[dict]          # [{timestamp, behavior, confidence}]
    engagement_over_time: List[dict]  # [{timestamp, score}]


# ─── Student Track Result ─────────────────────────────────────────────────────

class StudentTrackResultOut(BaseModel):
    id: str
    video_id: str
    track_id: int
    total_frames: int
    attentive_frames: int
    sleeping_frames: int
    distraction_events: int
    avg_confidence: float
    dominant_behavior: str
    attention_pct: float
    photo_url: Optional[str] = None


# ─── Dashboard ────────────────────────────────────────────────────────────────

class DashboardOut(BaseModel):
    stats: dict
    recent_videos: List[VideoOut]
    top_behaviors: dict


# ─── Student ─────────────────────────────────────────────────────────────────

class StudentCreate(BaseModel):
    name: str
    class_name: str


class StudentOut(BaseModel):
    id: str
    name: str
    class_name: str
    teacher_id: str
    created_at: datetime

    class Config:
        from_attributes = True

