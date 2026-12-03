"""Granizo, helada y viento fuerte (D54): lo carga el dueño del punto; el mapa público lo muestra con la misma
ubicación aproximada (±2 km) que la lluvia, sin nombre del establecimiento."""
import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..domain.privacy import approx_location
from ..models import AuditLog, Gauge, Territory, User, WeatherEvent
from ..schemas import EventIn, EventOut, PublicEventOut
from ..security import current_user
from .gauges import owned_gauge
from .public import PUBLIC_STATUSES, today_local

router = APIRouter(tags=["eventos"])
MAX_DAYS = 366


@router.post("/events", response_model=EventOut)
def upsert_event(body: EventIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Un evento por punto, día y tipo: si ya existe se actualiza la intensidad y el comentario."""
    g = owned_gauge(db, user, body.gauge_id)
    if body.observation_date > today_local():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "La fecha no puede ser futura.")
    e = db.scalar(select(WeatherEvent).where(WeatherEvent.gauge_id == g.id, WeatherEvent.observation_date ==
                                             body.observation_date, WeatherEvent.kind == body.kind))
    before = None
    if e:
        before = {"intensity": e.intensity, "comment": e.comment}
        e.intensity, e.comment = body.intensity, body.comment
    else:
        e = WeatherEvent(recorded_by_user_id=user.id, **body.model_dump())
        db.add(e)
    db.flush()
    db.add(AuditLog(actor_user_id=user.id, action="UPDATE" if before else "CREATE", entity_type="weather_event",
                    entity_id=e.id, before_data=before, after_data=body.model_dump(mode="json")))
    db.commit()
    return e


@router.get("/gauges/{gauge_id}/events", response_model=list[EventOut])
def list_events(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                user: User = Depends(current_user), db: Session = Depends(get_db)):
    g = owned_gauge(db, user, gauge_id)
    if date_from > date_to or (date_to - date_from).days > 3660:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Rango de fechas inválido.")
    return db.scalars(select(WeatherEvent).where(WeatherEvent.gauge_id == g.id,
                                                 WeatherEvent.observation_date.between(date_from, date_to))
                      .order_by(WeatherEvent.observation_date.desc(), WeatherEvent.kind)).all()


@router.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = db.get(WeatherEvent, event_id)
    if not e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado.")
    owned_gauge(db, user, e.gauge_id)
    db.add(AuditLog(actor_user_id=user.id, action="DELETE", entity_type="weather_event", entity_id=e.id,
                    before_data={"date": e.observation_date.isoformat(), "kind": e.kind, "intensity": e.intensity},
                    after_data=None))
    db.delete(e)
    db.commit()


@router.get("/public/events", response_model=list[PublicEventOut])
def public_events(days: int = Query(7, ge=1, le=30), db: Session = Depends(get_db)):
    """Eventos de los últimos `days` días en puntos compartidos, con ubicación aproximada."""
    d2 = today_local(); d1 = d2 - timedelta(days=days - 1)
    q = (select(WeatherEvent, Gauge).join(Gauge, Gauge.id == WeatherEvent.gauge_id)
         .where(Gauge.visibility == "PUBLIC_APPROX", Gauge.status.in_(PUBLIC_STATUSES),
                WeatherEvent.observation_date.between(d1, d2)).order_by(WeatherEvent.observation_date.desc()))
    names = {t.id: t.name for t in db.scalars(select(Territory))}
    out = []
    for e, g in db.execute(q):
        lat, lon = approx_location(g.id, g.lat, g.lon)
        out.append(PublicEventOut(observation_date=e.observation_date, kind=e.kind, intensity=e.intensity, lat=lat,
                                  lon=lon, department_name=names.get(g.territory_id)))
    return out
