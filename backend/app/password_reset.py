"""Recuperación de clave (D50): enlaces de un solo uso, solo se guarda el hash; correo opcional por Resend."""
from __future__ import annotations

import hashlib
import json
import logging
import secrets
import urllib.request
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .config import settings
from .models import PasswordReset, User

log = logging.getLogger("clave")
EMAIL_TTL = timedelta(hours=1)
ADMIN_TTL = timedelta(hours=48)        # va por WhatsApp: puede tardar en leerse
MAX_EMAILS_PER_HOUR = 3


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def link(token: str) -> str:
    return f"{settings.app_url.rstrip('/')}/#clave={token}"


def create(db: Session, u: User, via: str) -> tuple[str, datetime]:
    """Nuevo enlace; anula los anteriores sin usar del mismo usuario."""
    now = datetime.now(timezone.utc)
    db.execute(update(PasswordReset).where(PasswordReset.user_id == u.id, PasswordReset.used_at.is_(None))
               .values(used_at=now))
    token = secrets.token_urlsafe(32)
    exp = now + (EMAIL_TTL if via == "EMAIL" else ADMIN_TTL)
    db.add(PasswordReset(user_id=u.id, token_hash=_hash(token), via=via, expires_at=exp))
    db.commit()
    return token, exp


def recent_emails(db: Session, u: User) -> int:
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    return db.scalar(select(func.count(PasswordReset.id)).where(
        PasswordReset.user_id == u.id, PasswordReset.via == "EMAIL", PasswordReset.created_at >= since)) or 0


def find_valid(db: Session, token: str) -> PasswordReset | None:
    r = db.scalar(select(PasswordReset).where(PasswordReset.token_hash == _hash(token)))
    if not r or r.used_at is not None:
        return None
    exp = r.expires_at if r.expires_at.tzinfo else r.expires_at.replace(tzinfo=timezone.utc)
    return r if exp > datetime.now(timezone.utc) else None


SUBJECT = "Elegí una clave nueva — Pluviómetro San Luis"


def _text(name: str, url: str) -> str:
    return (f"Hola {name}:\n\nPara elegir una clave nueva entrá a este enlace (vale 1 hora y se usa una sola vez):\n"
            f"{url}\n\nSi no lo pediste, ignorá este correo: tu clave sigue igual.\n\nPluviómetro Provincial de San Luis")


def _request(to: str, name: str, url: str) -> urllib.request.Request | None:
    """Pedido HTTPS al proveedor configurado: Brevo, si no Resend; None si no hay ninguno."""
    if settings.brevo_api_key and settings.mail_from_email:
        body = {"sender": {"name": settings.mail_from_name, "email": settings.mail_from_email},
                "to": [{"email": to, "name": name}], "subject": SUBJECT, "textContent": _text(name, url)}
        return urllib.request.Request("https://api.brevo.com/v3/smtp/email", data=json.dumps(body).encode(), method="POST",
                                      headers={"api-key": settings.brevo_api_key.strip(), "accept": "application/json",
                                               "Content-Type": "application/json"})
    if settings.resend_api_key:
        body = {"from": settings.mail_from, "to": [to], "subject": SUBJECT, "text": _text(name, url)}
        return urllib.request.Request("https://api.resend.com/emails", data=json.dumps(body).encode(), method="POST",
                                      headers={"Authorization": f"Bearer {settings.resend_api_key.strip()}",
                                               "Content-Type": "application/json"})
    return None


def send_email(to: str, name: str, url: str) -> bool:
    """Envía el enlace por correo. Sin proveedor configurado devuelve False (no es error)."""
    req = _request(to, name, url)
    if req is None:
        return False
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return 200 <= r.status < 300
    except Exception as e:  # nunca mostrar la clave ni el enlace en el log
        log.warning("No se pudo enviar el correo de clave: %s", type(e).__name__)
        return False
