"""Contraseñas con scrypt (stdlib, memory-hard) y JWT de acceso/refresh."""
import base64
import hashlib
import hmac
import os
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User

_N, _R, _P = 2**14, 8, 1


def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, n, r, p, s, h = stored.split("$")
        dk = hashlib.scrypt(pw.encode(), salt=base64.b64decode(s), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(dk, base64.b64decode(h))
    except Exception:
        return False


def make_token(user_id: uuid.UUID, kind: str) -> str:
    delta = (timedelta(minutes=settings.jwt_access_minutes) if kind == "access"
             else timedelta(days=settings.jwt_refresh_days))
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user_id), "typ": kind, "iat": now, "exp": now + delta},
                      settings.jwt_secret, algorithm="HS256")


def _decode(token: str, kind: str) -> dict:
    try:
        data = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión vencida o inválida.")
    if data.get("typ") != kind:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token incorrecto.")
    return data


def decode_token(token: str, kind: str) -> uuid.UUID:
    return uuid.UUID(_decode(token, kind)["sub"])


def user_for_token(db: Session, token: str, kind: str) -> User:
    """Usuario activo del token; rechaza sesiones emitidas antes del último cambio de clave."""
    data = _decode(token, kind)
    user = db.get(User, uuid.UUID(data["sub"]))
    if not user or user.status != "ACTIVE":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuario no válido.")
    ch = user.password_changed_at
    if ch and int(data.get("iat", 0)) < int((ch if ch.tzinfo else ch.replace(tzinfo=timezone.utc)).timestamp()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "La clave cambió: ingresá de nuevo.")
    return user


_bearer = HTTPBearer(auto_error=False)


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
                 db: Session = Depends(get_db)) -> User:
    if not cred:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Iniciá sesión.")
    return user_for_token(db, cred.credentials, "access")


def user_from_authorization(authorization: str | None, db: Session) -> User | None:
    """Usuario a partir de un encabezado 'Bearer …', o None (sin lanzar error)."""
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    try:
        return user_for_token(db, authorization.split(" ", 1)[1], "access")
    except HTTPException:
        return None
