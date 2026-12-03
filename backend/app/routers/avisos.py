"""Suscripción a avisos "llovió cerca tuyo" (D57)."""
from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import push
from ..db import get_db
from ..models import PushSubscription, User
from ..security import current_user

router = APIRouter(tags=["avisos"])


class Keys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class SubIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000, pattern=r"^https://")
    keys: Keys


class Unsub(BaseModel):
    endpoint: str


@router.get("/push/key")
def push_key():
    return {"public_key": push.public_key_b64()}


@router.post("/push/subscribe", status_code=201)
def subscribe(body: SubIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint))
    if s:
        s.user_id, s.p256dh, s.auth = user.id, body.keys.p256dh, body.keys.auth
    else:
        db.add(PushSubscription(user_id=user.id, endpoint=body.endpoint, p256dh=body.keys.p256dh, auth=body.keys.auth))
    db.commit()
    return {"ok": True}


@router.post("/push/unsubscribe")
def unsubscribe(body: Unsub, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint,
                                                 PushSubscription.user_id == user.id))
    if s:
        db.delete(s); db.commit()
    return {"ok": True}


@router.get("/alerts/nearby")
def nearby(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lo mismo que dispara el aviso, para mostrar un cartel en Cargar (sin consultar el portal en vivo)."""
    return [{"gauge_id": n.gauge.id, "gauge_name": n.gauge.name, "date": n.day, "mm": n.mm, "source": n.source}
            for n in push.rain_nearby(db, user, fetch_9to9=_cached_only)]


def _cached_only(d):
    raise RuntimeError("sin consulta en vivo")   # usa solo la caché de 15 min si ya la llenó el envío de avisos


@router.post("/admin/alerts/run")
def run(x_import_token: str | None = Header(default=None), authorization: str | None = Header(default=None),
        db: Session = Depends(get_db)):
    """Envía los avisos pendientes. Lo llama el programador diario (X-Import-Token) o un administrador."""
    from .rem import _authorized
    _authorized(x_import_token, db, authorization)
    return push.run_alerts(db)
