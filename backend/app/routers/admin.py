"""Panel del administrador de la red: todos los datos, con coordenadas exactas, para usarlos como fuente."""
import csv
import io
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from .. import password_reset as pr
from ..models import AuditLog, Establishment, Gauge, RainObservation, User
from ..security import current_user

router = APIRouter(prefix="/admin", tags=["administración"])


def admin_user(user: User = Depends(current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado.")
    return user


@router.get("/stats")
def stats(_: User = Depends(admin_user), db: Session = Depends(get_db)):
    c = lambda q: db.scalar(q) or 0
    return {
        "users": c(select(func.count(User.id))),
        "gauges": c(select(func.count(Gauge.id))),
        "gauges_public": c(select(func.count(Gauge.id)).where(Gauge.visibility == "PUBLIC_APPROX")),
        "observations": c(select(func.count(RainObservation.id))),
        "last_observation_date": db.scalar(select(func.max(RainObservation.observation_date))),
    }


ADMIN_COLUMNS = ["observation_date", "rainfall_mm", "measurement_status", "reading_qualifier", "instrument", "validation_status", "pluviometer_id",
                 "pluviometer_code", "pluviometer_name", "establishment_name", "contributor", "latitude", "longitude",
                 "location_source", "location_accuracy_m", "visibility", "gauge_status", "observed_at", "recorded_at",
                 "source_type", "comment"]


@router.get("/observations.csv")
def all_observations(date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                     _: User = Depends(admin_user), db: Session = Depends(get_db)):
    """Todas las mediciones de la red (incluye pluviómetros privados) con coordenadas exactas.
    Solo filas medidas: un día sin fila es "sin medición", nunca 0 mm."""
    if date_to < date_from or (date_to - date_from).days > 3660:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Período inválido (máximo 10 años).")
    q = (select(RainObservation, Gauge, Establishment, User)
         .join(Gauge, RainObservation.gauge_id == Gauge.id)
         .join(Establishment, Gauge.establishment_id == Establishment.id)
         .join(User, Gauge.owner_user_id == User.id)
         .where(RainObservation.observation_date.between(date_from, date_to))
         .order_by(RainObservation.observation_date, Gauge.code))
    buf = io.StringIO()
    buf.write(f"# red=Pluviómetro Provincial de San Luis; periodo={date_from}/{date_to}; unidad=mm; "
              f"coordenadas=WGS84 exactas (uso interno); dias_sin_fila=sin medición; "
              f"REPORTED_*=reporte sin medición (sin mm); OVERFLOW=al menos; TRACE=llovió <1 mm\n")
    w = csv.writer(buf)
    w.writerow(ADMIN_COLUMNS)
    for o, g, e, u in db.execute(q):
        mm = "" if o.measurement_status in ("REPORTED_RAIN", "REPORTED_DRY") else f"{o.rainfall_mm:.2f}"
        w.writerow([o.observation_date.isoformat(), mm, o.measurement_status, o.reading_qualifier or "", g.instrument,
                    o.validation_status,
                    g.id, g.code, g.name, e.name, u.display_name, g.lat, g.lon, g.location_source,
                    g.location_accuracy_m if g.location_accuracy_m is not None else "", g.visibility, g.status,
                    o.observed_at.isoformat() if o.observed_at else "", o.recorded_at.isoformat(), o.source_type,
                    o.comment or ""])
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="red_lluvias_{date_from}_{date_to}.csv"'})


@router.get("/users")
def users(q: str = "", admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    """Usuarios (hasta 50), para ayudar a quien perdió la clave."""
    st = select(User).order_by(User.created_at.desc()).limit(50)
    if q.strip():
        like = f"%{q.strip().lower()}%"
        st = st.where(func.lower(User.email).like(like) | func.lower(User.display_name).like(like))
    return [{"id": u.id, "email": u.email, "display_name": u.display_name, "created_at": u.created_at,
             "status": u.status} for u in db.scalars(st)]


@router.post("/users/{user_id}/reset-link")
def reset_link(user_id: uuid.UUID, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    """Enlace de un solo uso (48 h) para mandar por WhatsApp cuando el correo no llega (D50)."""
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado.")
    token, exp = pr.create(db, u, "ADMIN")
    db.add(AuditLog(actor_user_id=admin.id, action="PASSWORD_RESET_LINK", entity_type="user", entity_id=u.id,
                    before_data=None, after_data={"expires_at": exp.isoformat()}))
    db.commit()
    return {"url": pr.link(token), "expires_at": exp}
