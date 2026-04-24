"""
Upload route — handles image/video upload, calls the AI analyzer, persists results.
"""
import json
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import Teacher, Student, Result
from app.schemas.schemas import MediaOut
from app.services.auth_service import get_current_teacher
from app.services.upload_service import upload_file_to_cloud, save_media_record
from app.ai.behavior_analyzer import analyze

router = APIRouter(prefix="/upload", tags=["Upload"])

ALLOWED_TYPES = {
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "video/mp4", "video/mpeg", "video/quicktime", "video/webm",
}
MAX_SIZE_MB = 100


@router.post("", response_model=MediaOut, status_code=201)
async def upload_media(
    student_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    teacher: Teacher = Depends(get_current_teacher),
):
    """
    Upload an image or video for a student.
    1. Validates the file type and ownership.
    2. Uploads to Cloudinary.
    3. Runs AI behavior analysis.
    4. Persists media + result records.
    """
    # Validate ownership
    student = db.query(Student).filter(
        Student.id == student_id, Student.teacher_id == teacher.id
    ).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Validate file type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

    # Read file bytes for AI (before uploading to preserve stream)
    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {MAX_SIZE_MB} MB limit")

    # Reset stream for Cloudinary upload
    import io
    file.file = io.BytesIO(file_bytes)

    # Upload to Cloudinary
    cloud_result = upload_file_to_cloud(file)

    # Save media record
    media = save_media_record(
        student_id=student_id,
        file_url=cloud_result["url"],
        file_type=cloud_result["file_type"],
        db=db,
    )

    # Run AI analysis
    ai_result = analyze(file_bytes, cloud_result["file_type"])

    # Persist result
    db_result = Result(
        media_id=media.id,
        behavior=ai_result["behavior"],
        confidence=ai_result["confidence"],
        raw_output=json.dumps(ai_result.get("all_scores", {})),
    )
    db.add(db_result)
    db.commit()

    return media
