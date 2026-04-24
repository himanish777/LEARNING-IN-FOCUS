"""
Admin service — hardcoded admin account, create/list teacher accounts.
Admin credentials: username=admin  password=password
"""
import bcrypt
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.models import User
from app.schemas.schemas import RegisterRequest

# ── Hardcoded admin credentials ────────────────────────────────────────────
# Fixed pre-computed bcrypt hash of "password" — avoids bcrypt key-derivation
# on every hot-reload (which is slow). Verified at startup below.
_ADMIN_USERNAME = "admin"
_ADMIN_PASSWORD_HASH = "$2b$12$xa.CX0ybnL.6UanxuLz/rej5kev3.DHpLumNn/sQ/JLrJoB2TDtXu"

# Sanity-check once at startup (raises immediately if hash is corrupt)
assert bcrypt.checkpw(b"password", _ADMIN_PASSWORD_HASH.encode()), \
    "Admin password hash is invalid — regenerate it."


def verify_admin(username: str, password: str) -> bool:
    if username != _ADMIN_USERNAME:
        return False
    return bcrypt.checkpw(password.encode(), _ADMIN_PASSWORD_HASH.encode())


def admin_login(username: str, password: str) -> dict:
    if not verify_admin(username, password):
        raise HTTPException(status_code=401, detail="Invalid admin credentials")
    token = create_access_token({"sub": "admin", "role": "admin"})
    return {"access_token": token, "token_type": "bearer"}


def get_admin_from_token(payload) -> None:
    """Raises 403 if the token is not an admin token."""
    if not payload or payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


def admin_create_teacher(data: RegisterRequest, db: Session) -> User:
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    pw_hash = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    user = User(name=data.name, email=data.email, password_hash=pw_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def admin_list_teachers(db: Session) -> list[User]:
    return db.query(User).order_by(User.created_at.desc()).all()


def admin_delete_teacher(teacher_id: str, db: Session) -> None:
    user = db.query(User).filter(User.id == teacher_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Teacher not found")
    db.delete(user)
    db.commit()
