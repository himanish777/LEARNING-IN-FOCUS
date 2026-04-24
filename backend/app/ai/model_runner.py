"""
Model Runner — Attention analysis using YOLO + DeepSORT + MediaPipe + UniGaze.
═══════════════════════════════════════════════════════════════════════════════

Models are loaded once on first call to analyze_video() and reused for all
subsequent videos.  The real inference is delegated to video_attention.py.
"""

import cv2
import logging
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from app.ai.video_attention import initialize_models, analyze_video_file, AttentionModels

logger = logging.getLogger(__name__)

# ─── Behavior Labels ─────────────────────────────────────────────────────────
# Labels that the attention model can emit.  Keep in sync with results.py
# POSITIVE_BEHAVIORS and the frontend BEHAVIOR_COLORS map.
BEHAVIOR_LABELS = [
    "Attentive",
    "Distracted",
    "Sleeping",
]

# ─── Model State ─────────────────────────────────────────────────────────────
_models: AttentionModels | None = None   # loaded lazily on first video


@dataclass
class FramePrediction:
    """Result for a single sampled frame."""
    frame_number:  int
    timestamp_ms:  float
    behavior:      str
    confidence:    float
    student_count: int
    all_scores:    dict = field(default_factory=dict)
    bbox_data:     list = field(default_factory=list)


@dataclass
class StudentSummary:
    """Per-student (DeepSORT track) summary across the full video."""
    track_id:           int
    total_frames:       int
    attentive_frames:   int
    sleeping_frames:    int
    distraction_events: int
    attention_pct:      float
    avg_confidence:     float
    dominant_behavior:  str
    face_crop_jpeg:     Optional[bytes]  # JPEG bytes or None


# ─── Internal helpers ─────────────────────────────────────────────────────────

def _reason_to_behavior(is_attentive: bool, reason: str) -> str:
    """Map a StudentState result to one of the frontend behavior labels."""
    if is_attentive:
        return "Attentive"
    if reason in ("Sleeping", "Drowsy (eyes closed)"):
        return "Sleeping"
    return "Distracted"


def _aggregate_frame(student_results: list) -> tuple[str, float, int, dict]:
    """
    Collapse per-student data for a single frame into one FramePrediction.

    Returns (dominant_behavior, avg_confidence, student_count, all_scores)
    """
    if not student_results:
        return "No Detection", 0.0, 0, {"Attentive": 0.0, "Distracted": 0.0, "Sleeping": 0.0}

    behaviors  = []
    confidences = []
    for s in student_results:
        beh = _reason_to_behavior(s["is_attentive"], s["reason"])
        behaviors.append(beh)
        confidences.append(s["confidence"])

    dominant   = Counter(behaviors).most_common(1)[0][0]
    avg_conf   = round(sum(confidences) / len(confidences), 4)
    total      = len(behaviors)
    all_scores = {
        label: round(behaviors.count(label) / total, 4)
        for label in BEHAVIOR_LABELS
    }
    return dominant, avg_conf, len(student_results), all_scores


# ─── Public API ──────────────────────────────────────────────────────────────

def load_model() -> None:
    """Load all attention models into memory (called lazily on first video)."""
    global _models
    if _models is None:
        logger.info("Loading attention models (first video — this may take a minute)…")
        _models = initialize_models()
        logger.info("Attention models loaded and ready.")


def analyze_video(file_path: str, fps: int = 1, output_video_path: Optional[str] = None) -> tuple[list[FramePrediction], list[StudentSummary], Optional[str]]:
    """
    Analyze a video file and return per-frame behavior predictions plus
    per-student summaries with optional face crop images.

    Parameters
    ----------
    file_path : str
        Absolute path to the uploaded video file saved in backend/uploads/.
    fps : int
        Frames per second to sample (default: 1 — one frame every second).

    Returns
    -------
    tuple[list[FramePrediction], list[StudentSummary]]
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Video file not found: {file_path}")

    # Load models on first call
    global _models
    if _models is None:
        load_model()

    raw_result = analyze_video_file(
        file_path=file_path,
        models=_models,
        sample_fps=fps,
        output_video_path=output_video_path,
    )
    raw_frames   = raw_result["frames"]
    raw_students = raw_result["student_summaries"]
    result_video = raw_result.get("result_video_path")

    # ── Per-frame predictions ─────────────────────────────────────────────────
    predictions: list[FramePrediction] = []
    for f in raw_frames:
        behavior, confidence, student_count, all_scores = _aggregate_frame(
            f["student_results"]
        )
        predictions.append(FramePrediction(
            frame_number  = f["frame_number"],
            timestamp_ms  = f["timestamp_ms"],
            behavior      = behavior,
            confidence    = confidence,
            student_count = student_count,
            all_scores    = all_scores,
            bbox_data     = [],
        ))

    # ── Per-student summaries ─────────────────────────────────────────────────
    student_summaries: list[StudentSummary] = []
    for sid, s in raw_students.items():
        # Encode face crop as JPEG bytes
        jpeg_bytes: Optional[bytes] = None
        crop_rgb = s.get("face_crop_rgb")
        if crop_rgb is not None:
            try:
                bgr = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2BGR)
                ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 85])
                if ok:
                    jpeg_bytes = bytes(buf)
            except Exception:
                pass

        # Dominant behavior: use avg_confidence (continuous gaze score) as the
        # ground truth — NOT attentive_frames, which is corrupted by the
        # state-machine startup delay (stays "Attentive" during the 2.5s
        # not_attentive_delay window even when the student isn't looking).
        avg_conf = s["avg_confidence"]
        sleeping_ratio = s["sleeping_frames"] / s["total_frames"] if s["total_frames"] > 0 else 0.0
        if sleeping_ratio > 0.5:
            dominant = "Sleeping"
        elif avg_conf >= 0.40:   # matches attentive_threshold in CFG
            dominant = "Attentive"
        else:
            dominant = "Distracted"

        student_summaries.append(StudentSummary(
            track_id           = s["track_id"],
            total_frames       = s["total_frames"],
            attentive_frames   = s["attentive_frames"],
            sleeping_frames    = s["sleeping_frames"],
            distraction_events = s["distraction_events"],
            attention_pct      = s["attention_pct"],
            avg_confidence     = s["avg_confidence"],
            dominant_behavior  = dominant,
            face_crop_jpeg     = jpeg_bytes,
        ))

    return predictions, student_summaries, result_video
