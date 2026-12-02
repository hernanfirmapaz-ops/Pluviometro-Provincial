from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import AuditLog, User
from ..schemas import LoginIn, RefreshIn, RegisterIn, TokenOut, UserOut
from ..security import current_user, decode_token, hash_password, make_token, verify_password

router = APIRouter(tags=["auth"])


def _grant_admin(db: Session, u: User) -> None:
    """Rol administrador solo para correos listados en ADMIN_EMAILS (variable del servidor)."""
    if not u.is_admin and u.email.lower() in settings.admin_email_set:
        u.is_admin = True
        db.add(AuditLog(actor_user_id=None, action="GRANT_ADMIN_FROM_ENV", entity_type="user", entity_id=u.id,
                        before_data={"is_admin": False}, after_data={"is_admin": True}))
        db.commit()


def _tokens(u: User) -> TokenOut:
    return TokenOut(access_token=make_token(u.id, "access"), refresh_token=make_token(u.id, "refresh"))


@router.post("/auth/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(func.lower(User.email) == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese correo ya tiene cuenta.")
    u = User(email=email, display_name=body.display_name.strip(), password_hash=hash_password(body.password),
             share_consent_at=datetime.now(timezone.utc) if body.share_consent else None)
    db.add(u)
    db.commit()
    _grant_admin(db, u)
    return _tokens(u)


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos.")
    _grant_admin(db, u)
    return _tokens(u)


@router.post("/auth/refresh", response_model=TokenOut)
def refresh(body: RefreshIn, db: Session = Depends(get_db)):
    u = db.get(User, decode_token(body.refresh_token, "refresh"))
    if not u or u.status != "ACTIVE":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuario no válido.")
    return _tokens(u)


@router.post("/auth/logout", status_code=204)
def logout():
    # JWT sin estado: el cliente descarta los tokens. Revocación con lista negra → Fase 1.1.
    return None


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
