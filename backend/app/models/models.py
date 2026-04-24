"""
SQLAlchemy ORM models — users (teachers), videos, frame_results, students.
Compatible with both SQLite (dev) and PostgreSQL (prod).
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text, Integer
from sqlalchemy.orm import relationship
from app.core.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class User(Base):
    """Teacher account."""
    __tablename__ = "users"

    id            = Column(String(36), primary_key=True, default=gen_uuid)
    name          = Column(String(255), nullable=False)
    email         = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at    = Column(DateTime, default=datetime.utcnow)

    videos   = relationship("Video",   back_populates="teacher", cascade="all, delete-orphan")
    students = relationship("Student", back_populates="teacher", cascade="all, delete-orphan")


class Video(Base):
    """Uploaded classroom video with processing status."""
    __tablename__ = "videos"

    id                = Column(String(36), primary_key=True, default=gen_uuid)
    teacher_id        = Column(String(36), ForeignKey("users.id"), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_path         = Column(String(1000), nullable=False)  # local storage path
    status            = Column(String(50), nullable=False, default="pending")
    # status values: pending | processing | completed | failed
    total_frames      = Column(Integer, nullable=True)
    processed_frames  = Column(Integer, default=0)
    duration_seconds  = Column(Float, nullable=True)
    error_message     = Column(Text, nullable=True)
    upload_time       = Column(DateTime, default=datetime.utcnow)
    completed_at      = Column(DateTime, nullable=True)
    result_video_path = Column(String(1000), nullable=True)  # annotated output video

    teacher       = relationship("User", back_populates="videos")
    frame_results   = relationship("FrameResult",        back_populates="video", cascade="all, delete-orphan")
    student_results = relationship("StudentTrackResult", back_populates="video", cascade="all, delete-orphan")


class FrameResult(Base):
    """Per-frame AI analysis result (OpenCV → YOLO → Swin classification)."""
    __tablename__ = "frame_results"

    id            = Column(String(36), primary_key=True, default=gen_uuid)
    video_id      = Column(String(36), ForeignKey("videos.id"), nullable=False)
    frame_number  = Column(Integer, nullable=False)
    timestamp_ms  = Column(Float, nullable=False)      # ms from video start
    behavior      = Column(String(255), nullable=False)
    confidence    = Column(Float, nullable=False)
    student_count = Column(Integer, default=1)         # YOLO detected persons
    bbox_data     = Column(Text, nullable=True)        # JSON bounding boxes
    raw_output    = Column(Text, nullable=True)        # JSON all class scores
    created_at    = Column(DateTime, default=datetime.utcnow)

    video = relationship("Video", back_populates="frame_results")


class StudentTrackResult(Base):
    """Per-student (DeepSORT track ID) summary for a processed video."""
    __tablename__ = "student_track_results"

    id                 = Column(String(36), primary_key=True, default=gen_uuid)
    video_id           = Column(String(36), ForeignKey("videos.id"), nullable=False)
    track_id           = Column(Integer, nullable=False)
    total_frames       = Column(Integer, default=0)
    attentive_frames   = Column(Integer, default=0)
    sleeping_frames    = Column(Integer, default=0)
    distraction_events = Column(Integer, default=0)
    avg_confidence     = Column(Float, default=0.0)
    dominant_behavior  = Column(String(50), default="")
    photo_path         = Column(String(1000), nullable=True)
    created_at         = Column(DateTime, default=datetime.utcnow)

    video = relationship("Video", back_populates="student_results")


class Student(Base):
    """Optional student roster for timeline tracking."""
    __tablename__ = "students_v2"

    id         = Column(String(36), primary_key=True, default=gen_uuid)
    name       = Column(String(255), nullable=False)
    class_name = Column(String(100), nullable=False)
    teacher_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    teacher = relationship("User", back_populates="students")
