from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from .. import password_reset as pr
from ..models import AuditLog, User
from ..schemas import ForgotIn, LoginIn, RefreshIn, RegisterIn, ResetIn, TokenOut, UserOut
from ..security import current_user, hash_password, make_token, user_for_token, verify_password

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
    return _tokens(user_for_token(db, body.refresh_token, "refresh"))


FORGOT_MSG = ("Si ese correo tiene cuenta, te mandamos un enlace para elegir una clave nueva (revisá también "
              "Spam). Si no llega, pedíselo al administrador de la red por WhatsApp.")


@router.post("/auth/forgot")
def forgot(body: ForgotIn, db: Session = Depends(get_db)):
    """Siempre responde lo mismo, exista o no el correo (no revela quién tiene cuenta)."""
    u = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    if u and u.status == "ACTIVE" and pr.recent_emails(db, u) < pr.MAX_EMAILS_PER_HOUR:
        token, _ = pr.create(db, u, "EMAIL")
        sent = pr.send_email(u.email, u.display_name, pr.link(token))
        db.add(AuditLog(actor_user_id=None, action="PASSWORD_RESET_REQUESTED", entity_type="user", entity_id=u.id,
                        before_data=None, after_data={"email_sent": sent}))
        db.commit()
    return {"detail": FORGOT_MSG}


@router.post("/auth/reset", response_model=TokenOut)
def reset(body: ResetIn, db: Session = Depends(get_db)):
    r = pr.find_valid(db, body.token)
    u = db.get(User, r.user_id) if r else None
    if not r or not u or u.status != "ACTIVE":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El enlace venció o ya se usó. Pedí uno nuevo.")
    now = datetime.now(timezone.utc).replace(microsecond=0)
    u.password_hash = hash_password(body.password)
    u.password_changed_at = now          # corta las sesiones abiertas en otros equipos
    r.used_at = now
    db.add(AuditLog(actor_user_id=u.id, action="PASSWORD_RESET_DONE", entity_type="user", entity_id=u.id,
                    before_data=None, after_data={"via": r.via}))
    db.commit()
    return _tokens(u)


@router.post("/auth/logout", status_code=204)
def logout():
    # JWT sin estado: el cliente descarta los tokens. Revocación con lista negra → Fase 1.1.
    return None


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
