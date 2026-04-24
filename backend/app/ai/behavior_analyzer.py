"""
AI Behavior Analysis Service
─────────────────────────────────────────────────────────────────────────────
This module is the integration point for the Swin Transformer model.

HOW TO PLUG IN YOUR REAL MODEL
───────────────────────────────
1. Place your model weights file (e.g., swin_behavior.pth) in:
       backend/app/ai/weights/swin_behavior.pth

2. Update `_load_model()` to load your actual model.

3. Update `_run_inference()` to preprocess the input and call the model.

4. The rest of the pipeline (HTTP endpoint → this service → DB) stays unchanged.

Current state: MOCK MODE — returns a random behavior label and confidence.
"""

import os
import random
from pathlib import Path

# ─── Behavior Labels ─────────────────────────────────────────────────────────
# Replace/extend this list with your actual model's output classes.
BEHAVIOR_LABELS = [
    "Attentive",
    "Distracted",
    "Sleeping",
    "Using Phone",
    "Writing Notes",
    "Participating",
    "Talking to Peer",
]

# Path where the real model weights should be placed
WEIGHTS_PATH = Path(__file__).parent / "weights" / "swin_behavior.pth"

# Global model instance (loaded once at startup)
_model = None


def _load_model():
    """
    Load the Swin Transformer model into memory.

    ── STUB ──
    Replace the body of this function with actual model loading code, e.g.:
        import torch
        from app.ai.model_definition import SwinBehaviorClassifier
        model = SwinBehaviorClassifier()
        model.load_state_dict(torch.load(WEIGHTS_PATH, map_location="cpu"))
        model.eval()
        return model
    """
    if not WEIGHTS_PATH.exists():
        # Model not yet provided — operate in mock mode
        return None

    # TODO: load real model here
    return None


def get_model():
    """Return the cached model instance, loading it on first call."""
    global _model
    if _model is None:
        _model = _load_model()
    return _model


def _run_inference(file_bytes: bytes, file_type: str) -> dict:
    """
    Run inference on raw file bytes.

    ── STUB ──
    Replace the body with actual preprocessing + model forward pass, e.g.:
        from PIL import Image
        import io, torch
        from torchvision import transforms

        transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
        ])
        image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        tensor = transform(image).unsqueeze(0)

        model = get_model()
        with torch.no_grad():
            logits = model(tensor)
            probs  = torch.softmax(logits, dim=-1)[0]
            idx    = probs.argmax().item()

        return {
            "behavior":   BEHAVIOR_LABELS[idx],
            "confidence": round(probs[idx].item(), 4),
            "all_scores": {label: round(probs[i].item(), 4)
                           for i, label in enumerate(BEHAVIOR_LABELS)},
        }

    Parameters
    ----------
    file_bytes : bytes
        Raw bytes of the uploaded image or video.
    file_type : str
        "image" or "video".

    Returns
    -------
    dict with keys: behavior, confidence, all_scores
    """
    model = get_model()

    if model is None:
        # ── MOCK MODE ──────────────────────────────────────────────────────
        label = random.choice(BEHAVIOR_LABELS)
        confidence = round(random.uniform(0.60, 0.99), 4)
        all_scores = {l: round(random.uniform(0.0, 1.0), 4) for l in BEHAVIOR_LABELS}
        # Normalise so scores sum to ~1
        total = sum(all_scores.values())
        all_scores = {k: round(v / total, 4) for k, v in all_scores.items()}
        all_scores[label] = confidence
        return {"behavior": label, "confidence": confidence, "all_scores": all_scores}

    # TODO: real inference path (replaces mock above)
    raise NotImplementedError("Real model inference not yet implemented.")


def analyze(file_bytes: bytes, file_type: str = "image") -> dict:
    """
    Public API consumed by the upload route.

    Returns
    -------
    {
        "behavior":   str,   # top predicted behavior label
        "confidence": float, # 0–1 confidence of the top prediction
        "all_scores": dict,  # per-class confidence scores
    }
    """
    return _run_inference(file_bytes, file_type)
