"""
Admin routes:
  POST /admin/login
  POST /admin/create-teacher
  GET  /admin/teachers
  DELETE /admin/teachers/{teacher_id}
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import decode_access_token
from app.schemas.schemas import RegisterRequest, UserOut
from app.services.admin_service import (
    admin_login,
    get_admin_from_token,
    admin_create_teacher,
    admin_list_teachers,
    admin_delete_teacher,
)
from fastapi.security import OAuth2PasswordBearer

router = APIRouter(prefix="/admin", tags=["Admin"])
admin_scheme = OAuth2PasswordBearer(tokenUrl="/admin/login")


class AdminLoginRequest(BaseModel):
    username: str
    password: str


def require_admin(token: str = Depends(admin_scheme)):
    payload = decode_access_token(token)
    get_admin_from_token(payload)


@router.post("/login")
def login(body: AdminLoginRequest):
    """Admin login — returns JWT with role=admin."""
    return admin_login(body.username, body.password)


@router.post("/create-teacher", response_model=UserOut, status_code=201,
             dependencies=[Depends(require_admin)])
def create_teacher(data: RegisterRequest, db: Session = Depends(get_db)):
    """Create a new teacher account (admin only)."""
    return admin_create_teacher(data, db)


@router.get("/teachers", response_model=List[UserOut],
            dependencies=[Depends(require_admin)])
def list_teachers(db: Session = Depends(get_db)):
    """List all teacher accounts (admin only)."""
    return admin_list_teachers(db)


@router.delete("/teachers/{teacher_id}", status_code=204,
               dependencies=[Depends(require_admin)])
def delete_teacher(teacher_id: str, db: Session = Depends(get_db)):
    """Delete a teacher account (admin only)."""
    admin_delete_teacher(teacher_id, db)
