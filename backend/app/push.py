"""Avisos Web Push "llovió cerca tuyo" (D57).

Claves VAPID: se derivan de JWT_SECRET (no hay que cargar nada en Render). Si se cambia JWT_SECRET, los celulares
tienen que volver a activar los avisos.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import lru_cache
from zoneinfo import ZoneInfo

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .domain import neighbors as nb
from .domain import rem
from .domain.privacy import approx_location
from .models import ExternalObservation, ExternalStation, Gauge, PushSent, PushSubscription, RainObservation, User

log = logging.getLogger("avisos")
P256_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
MIN_MM = Decimal(5)           # lluvia que justifica avisar
GAUGE_KM = 10                 # pluviómetros de otros productores que cuentan
TZ = ZoneInfo("America/Argentina/San_Luis")


@lru_cache(maxsize=1)
def vapid_key() -> ec.EllipticCurvePrivateKey:
    seed = hmac.new(settings.jwt_secret.encode(), b"pluviometro-vapid-v1", hashlib.sha256).digest()
    return ec.derive_private_key(int.from_bytes(seed, "big") % (P256_N - 1) + 1, ec.SECP256R1())


def public_key_b64() -> str:
    raw = vapid_key().public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _private_b64() -> str:
    der = vapid_key().private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption())
    return base64.urlsafe_b64encode(der).rstrip(b"=").decode()


def send(sub: PushSubscription, payload: dict) -> str:
    """'ok' | 'gone' (suscripción vencida: borrarla) | 'error'."""
    from pywebpush import WebPushException, webpush
    try:
        webpush({"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}}, json.dumps(payload),
                 vapid_private_key=_private_b64(), vapid_claims={"sub": "mailto:avisos@pluviometro-sanluis.ar"},
                 ttl=6 * 3600, timeout=15)
        return "ok"
    except WebPushException as e:
        code = getattr(e.response, "status_code", None)
        return "gone" if code in (404, 410) else "error"
    except Exception as e:
        log.warning("Aviso no enviado: %s", type(e).__name__)
        return "error"


@dataclass
class Nearby:
    gauge: Gauge
    day: date
    mm: Decimal
    source: str


def rain_nearby(db: Session, user: User, now: datetime | None = None, fetch_9to9=rem.fetch_9to9) -> list[Nearby]:
    """Puntos del usuario donde llovió cerca (≥5 mm) y el usuario no cargó ni hoy ni ayer.
    Fuentes: REM más cercana (≤30 km; ventana 9→9 de hoy si ya pasaron las 9, si no el día de ayer) y pluviómetros
    compartidos de otros productores a ≤10 km (lectura de hoy o de ayer)."""
    now = now or datetime.now(TZ)
    today = now.date(); yday = today - timedelta(days=1)
    gauges = db.scalars(select(Gauge).where(Gauge.owner_user_id == user.id, Gauge.status == "ACTIVE")).all()
    if not gauges:
        return []
    loaded = {g for (g,) in db.execute(select(RainObservation.gauge_id).where(
        RainObservation.gauge_id.in_([g.id for g in gauges]), RainObservation.observation_date.in_([today, yday])))}
    pending = [g for g in gauges if g.id not in loaded]
    if not pending:
        return []
    stations = db.scalars(select(ExternalStation).where(ExternalStation.active)).all()
    others = db.scalars(select(Gauge).where(Gauge.visibility == "PUBLIC_APPROX", Gauge.owner_user_id != user.id,
                                            Gauge.status == "ACTIVE")).all()
    obs_others = {}
    if others:
        for o in db.scalars(select(RainObservation).where(RainObservation.gauge_id.in_([g.id for g in others]),
                                                         RainObservation.observation_date.in_([today, yday]),
                                                         RainObservation.measurement_status == "RECORDED_RAIN")):
            obs_others[o.gauge_id] = max(obs_others.get(o.gauge_id, Decimal(0)), Decimal(o.rainfall_mm))
    live = nb.live_9to9(today, fetch_9to9) if now.hour >= 9 else {}
    out = []
    for g in pending:
        best: tuple[Decimal, str] | None = None
        near = nb.nearby(stations, g.lat, g.lon)
        if near:
            s, k = near[0]
            mm9, h9 = live.get(rem.name_key(s.name), (None, 0))
            if mm9 is not None and h9 >= rem.FULL_DAY_HOURS:
                best = (Decimal(mm9), f"la estación REM {s.name} ({round(k)} km)")
            else:
                e = db.scalar(select(ExternalObservation).where(ExternalObservation.station_id == s.id,
                                                                ExternalObservation.observation_date == yday))
                if e and e.rainfall_mm is not None and (e.coverage_hours or 0) >= rem.FULL_DAY_HOURS and e.quality_flag != "AISLADO":
                    best = (Decimal(e.rainfall_mm), f"la estación REM {s.name} ({round(k)} km)")
        vals = []
        for o in others:
            if o.id in obs_others:
                alat, alon = approx_location(o.id, o.lat, o.lon)
                if rem.km(g.lat, g.lon, alat, alon) <= GAUGE_KM:
                    vals.append(obs_others[o.id])
        if vals:
            m = sorted(vals)[len(vals) // 2]
            if best is None or m > best[0]:
                best = (m, f"{len(vals)} productor(es) a menos de {GAUGE_KM} km")
        if best and best[0] >= MIN_MM:
            out.append(Nearby(g, today, best[0], best[1]))
    return out


def run_alerts(db: Session, now: datetime | None = None, fetch_9to9=rem.fetch_9to9, sender=send) -> dict:
    """Un aviso por usuario y día como máximo (registrado por punto en push_sent)."""
    users = db.scalars(select(User).where(User.status == "ACTIVE", User.id.in_(select(PushSubscription.user_id)))).all()
    sent = skipped = gone = 0
    for u in users:
        items = [n for n in rain_nearby(db, u, now, fetch_9to9)
                 if not db.scalar(select(PushSent.id).where(PushSent.gauge_id == n.gauge.id,
                                                            PushSent.observation_date == n.day, PushSent.kind == "RAIN_NEARBY"))]
        if not items:
            skipped += 1; continue
        first = items[0]
        more = f" (y {len(items) - 1} punto(s) más)" if len(items) > 1 else ""
        payload = {"title": f"🌧️ Llovió cerca de {first.gauge.name}",
                   "body": f"{fmt(first.mm)} mm en {first.source}{more}. ¿Cuánto llovió en tu campo?", "url": "/"}
        ok = False
        for sub in db.scalars(select(PushSubscription).where(PushSubscription.user_id == u.id)).all():
            r = sender(sub, payload)
            if r == "gone":
                db.delete(sub); gone += 1
            ok = ok or r == "ok"
        if ok:
            for n in items:
                db.add(PushSent(gauge_id=n.gauge.id, observation_date=n.day, kind="RAIN_NEARBY",
                                detail={"mm": str(n.mm), "source": n.source}))
            sent += 1
        db.commit()
    return {"users_notified": sent, "users_without_alert": skipped, "subscriptions_removed": gone}


def fmt(mm: Decimal) -> str:
    return f"{mm:.1f}".rstrip("0").rstrip(".").replace(".", ",")
