"""
Student routes:
  GET  /student/{student_id}/timeline
  POST /students
  GET  /students
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models.models import Student, User
from app.schemas.schemas import StudentCreate, StudentOut
from app.services.auth_service import get_current_user

router = APIRouter(tags=["Students"])


@router.get("/student/{student_id}/timeline")
def student_timeline(
    student_id: str,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    """Placeholder — returns empty timeline. Extend when students are linked to frame results."""
    student = db.query(Student).filter(
        Student.id == student_id,
        Student.teacher_id == teacher.id,
    ).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return {
        "student_id": student.id,
        "name": student.name,
        "class_name": student.class_name,
        "timeline": [],  # Populated when YOLO tracking is enabled
    }


@router.post("/students", response_model=StudentOut, status_code=201)
def create_student(
    data: StudentCreate,
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    student = Student(name=data.name, class_name=data.class_name, teacher_id=teacher.id)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@router.get("/students", response_model=List[StudentOut])
def list_students(
    db: Session = Depends(get_db),
    teacher: User = Depends(get_current_user),
):
    return db.query(Student).filter(Student.teacher_id == teacher.id).all()

