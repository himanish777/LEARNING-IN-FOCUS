"""
Auth routes: POST /login, POST /logout, GET /me
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.schemas import LoginRequest, TokenResponse, UserOut
from app.services.auth_service import login_user, get_current_user
from app.models.models import User

router = APIRouter(tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """Login and receive a JWT access token."""
    return login_user(data, db)


@router.post("/logout")
def logout():
    """Logout — client discards the token."""
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    """Return current authenticated teacher's profile."""
    return current_user
