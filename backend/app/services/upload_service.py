"""
File upload service — uploads to Cloudinary and saves URL to DB.
"""
import cloudinary
import cloudinary.uploader
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Media


def _configure_cloudinary():
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True,
    )


def upload_file_to_cloud(file: UploadFile) -> dict:
    """Upload a file to Cloudinary and return the secure URL and resource type."""
    _configure_cloudinary()

    content_type = file.content_type or ""
    resource_type = "video" if content_type.startswith("video") else "image"

    try:
        result = cloudinary.uploader.upload(
            file.file,
            resource_type=resource_type,
            folder="rtrp/uploads",
        )
        return {"url": result["secure_url"], "file_type": resource_type}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")


def save_media_record(student_id: str, file_url: str, file_type: str, db: Session) -> Media:
    """Persist the media record in the database."""
    media = Media(student_id=student_id, file_url=file_url, file_type=file_type)
    db.add(media)
    db.commit()
    db.refresh(media)
    return media
