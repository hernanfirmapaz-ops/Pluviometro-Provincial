import csv
import io
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..domain.rain import (REPORTED, MeasurementStatus, RainValueError, calendar, check_coherence, day_value,
                           is_extreme, status_for, summarize)
from ..models import Gauge, ObservationRevision, RainObservation, User
from ..schemas import (CorrectionIn, DayOut, MonthOut, ObservationIn, ObservationOut, RejectIn, RevisionOut,
                       SummaryOut)
from ..security import current_user
from .gauges import NOT_FOUND, owned_gauge

router = APIRouter(tags=["mediciones y análisis"])


def _payload(o: RainObservation) -> dict:
    return {"observation_date": o.observation_date.isoformat(), "rainfall_mm": str(o.rainfall_mm),
            "measurement_status": o.measurement_status, "reading_qualifier": o.reading_qualifier,
            "validation_status": o.validation_status,
            "comment": o.comment, "observed_at": o.observed_at.isoformat() if o.observed_at else None}


def _revise(db: Session, o: RainObservation, user: User, prev: dict | None, reason: str) -> None:
    n = len(db.scalars(select(ObservationRevision.id).where(ObservationRevision.observation_id == o.id)).all())
    db.add(ObservationRevision(observation_id=o.id, revision_number=n + 1, previous_payload=prev,
                               new_payload=_payload(o), reason=reason, changed_by_user_id=user.id))


def owned_observation(db: Session, user: User, obs_id: uuid.UUID) -> RainObservation:
    o = db.get(RainObservation, obs_id)
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    owned_gauge(db, user, o.gauge_id)
    return o


@router.post("/observations", response_model=ObservationOut, status_code=201,
             responses={200: {"description": "Reintento idempotente: ya existía"},
                        409: {"description": "Ya hay medición para ese pluviómetro y día"},
                        422: {"description": "Valor extremo sin confirmar o incoherente"}})
def create_observation(body: ObservationIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    g = owned_gauge(db, user, body.gauge_id)

    # Idempotencia: el mismo client_operation_id devuelve la misma medición, sin duplicar.
    if body.client_operation_id:
        prev = db.scalar(select(RainObservation).where(
            RainObservation.client_operation_id == body.client_operation_id))
        if prev:
            if prev.gauge_id != body.gauge_id:
                raise HTTPException(status.HTTP_409_CONFLICT, "client_operation_id ya usado en otra operación.")
            return JSONResponse(ObservationOut.model_validate(prev).model_dump(mode="json"), status_code=200)

    q = body.reading_qualifier
    st = body.measurement_status or (MeasurementStatus.RECORDED_RAIN if q == "TRACE" else status_for(body.rainfall_mm))
    if g.instrument == "NONE" and st not in REPORTED:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "Este punto no tiene medidor: solo se puede informar si llovió o no.")
    try:
        check_coherence(st, body.rainfall_mm, q)
    except RainValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))
    if is_extreme(body.rainfall_mm) and not body.confirm_extreme:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            {"code": "EXTREME_VALUE", "message":
                             f"{body.rainfall_mm} mm es un valor muy alto. Confirmá que es correcto."})

    existing = db.scalar(select(RainObservation).where(
        RainObservation.gauge_id == body.gauge_id, RainObservation.observation_date == body.observation_date))
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, {
            "code": "DUPLICATE_DAY",
            "message": "Ya hay una medición para ese pluviómetro y día. Usá 'Corregir' si querés cambiarla.",
            "existing": ObservationOut.model_validate(existing).model_dump(mode="json")})

    o = RainObservation(gauge_id=body.gauge_id, observation_date=body.observation_date,
                        rainfall_mm=body.rainfall_mm, measurement_status=st.value, reading_qualifier=q,
                        observed_at=body.observed_at,
                        recorded_by_user_id=user.id, comment=body.comment,
                        client_operation_id=body.client_operation_id,
                        validation_status="PENDING_REVIEW" if st == MeasurementStatus.PENDING_REVIEW else "UNVALIDATED")
    db.add(o)
    db.flush()
    _revise(db, o, user, None, "Alta")
    db.commit()
    return o


@router.get("/observations/{obs_id}", response_model=ObservationOut)
def get_observation(obs_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return owned_observation(db, user, obs_id)


@router.post("/observations/{obs_id}/corrections", response_model=ObservationOut)
def correct_observation(obs_id: uuid.UUID, body: CorrectionIn, user: User = Depends(current_user),
                        db: Session = Depends(get_db)):
    o = owned_observation(db, user, obs_id)
    if is_extreme(body.rainfall_mm) and not body.confirm_extreme:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            {"code": "EXTREME_VALUE", "message": "Valor muy alto. Confirmá que es correcto."})
    q = body.reading_qualifier
    st = MeasurementStatus.RECORDED_RAIN if q == "TRACE" else status_for(body.rainfall_mm)
    g = db.get(Gauge, o.gauge_id)
    if g.instrument == "NONE":
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Este punto no tiene medidor: no lleva milímetros.")
    try:
        check_coherence(st, body.rainfall_mm, q)
    except RainValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))
    prev = _payload(o)
    o.rainfall_mm = body.rainfall_mm
    o.measurement_status = st.value
    o.reading_qualifier = q
    o.validation_status = "UNVALIDATED"
    if body.comment is not None:
        o.comment = body.comment
    _revise(db, o, user, prev, body.reason)
    db.commit()
    return o


@router.post("/observations/{obs_id}/reject", response_model=ObservationOut)
def reject_observation(obs_id: uuid.UUID, body: RejectIn, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    o = owned_observation(db, user, obs_id)
    prev = _payload(o)
    o.measurement_status = MeasurementStatus.REJECTED.value
    o.validation_status = "REJECTED"
    _revise(db, o, user, prev, body.reason)
    db.commit()
    return o


@router.get("/observations/{obs_id}/revisions", response_model=list[RevisionOut])
def list_revisions(obs_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_observation(db, user, obs_id)
    return db.scalars(select(ObservationRevision).where(ObservationRevision.observation_id == obs_id)
                      .order_by(ObservationRevision.revision_number)).all()


def _rows(db: Session, gauge_id: uuid.UUID, d1: date, d2: date) -> list[RainObservation]:
    return db.scalars(select(RainObservation).where(
        RainObservation.gauge_id == gauge_id, RainObservation.observation_date.between(d1, d2))
        .order_by(RainObservation.observation_date)).all()


def _check_range(d1: date, d2: date) -> None:
    if d2 < d1:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "La fecha final es anterior a la inicial.")
    if (d2 - d1).days > 3660:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Período máximo: 10 años por consulta.")


@router.get("/gauges/{gauge_id}/observations", response_model=list[ObservationOut])
def gauge_observations(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                       user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_gauge(db, user, gauge_id)
    _check_range(date_from, date_to)
    return _rows(db, gauge_id, date_from, date_to)


def neighbor_checks(db: Session, g: Gauge, obs: list[RainObservation], live: bool = False) -> dict[date, dict]:
    """Control contra las estaciones REM a ≤30 km (D47), para lecturas medidas (no avisos sin medir).
    live=True: si falta la ventana 9→9 de ayer u hoy, se pide al portal en el momento (D50)."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    from ..domain import neighbors as nb
    from ..domain import rem
    from ..models import ExternalObservation, ExternalStation
    measured = [o for o in obs if o.measurement_status in ("RECORDED_RAIN", "RECORDED_ZERO")]
    if not measured:
        return {}
    near = nb.nearby(db.scalars(select(ExternalStation).where(ExternalStation.active)).all(), g.lat, g.lon)
    if not near:
        return {o.observation_date: {"verdict": "SIN_REFERENCIA"} for o in measured}
    d1 = min(o.observation_date for o in measured); d2 = max(o.observation_date for o in measured) + timedelta(days=1)
    rows: dict = {s.id: {} for s, _ in near}
    for e in db.scalars(select(ExternalObservation).where(ExternalObservation.station_id.in_(list(rows)),
                                                          ExternalObservation.observation_date.between(d1, d2))):
        rows[e.station_id][e.observation_date] = (e.rainfall_mm, e.coverage_hours, e.rainfall_9to9_mm, e.coverage_9to9_hours)
    if live:
        now = datetime.now(ZoneInfo("America/Argentina/San_Luis"))
        today = now.date()
        want = {d for o in measured for d in (o.observation_date, o.observation_date + timedelta(days=1))
                if today - timedelta(days=1) <= d <= today and (d < today or now.hour >= 9)}
        for d in sorted(want):
            if any((rows[s.id].get(d) or (None, 0, None, 0))[2] is not None for s, _ in near):
                continue
            data = nb.live_9to9(d, rem.fetch_9to9)
            for s, _ in near:
                mm9, h9 = data.get(rem.name_key(s.name), (None, 0))
                if mm9 is not None and h9 > 0:
                    day = rows[s.id].get(d) or (None, 0, None, 0)
                    rows[s.id][d] = (day[0], day[1], mm9, h9)
    out = {}
    for o in measured:
        refs = [nb.StationRef(s.name, k, nb.windows_for(rows[s.id], o.observation_date)) for s, k in near]
        out[o.observation_date] = nb.compare(o.rainfall_mm, o.reading_qualifier, g.instrument, refs)
    return out


@router.get("/analytics/gauge/{gauge_id}/neighbors")
def gauge_neighbors(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                    live: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Por cada día con lectura medida: COINCIDE / DIFERENCIA / SIN_REFERENCIA frente a la REM cercana."""
    g = owned_gauge(db, user, gauge_id)
    _check_range(date_from, date_to)
    checks = neighbor_checks(db, g, list(_rows(db, gauge_id, date_from, date_to)), live=live and (date_to - date_from).days <= 2)
    return [{"date": d, **v} for d, v in sorted(checks.items())]


@router.get("/analytics/gauge/{gauge_id}/normal")
def gauge_normal(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lluvia normal del período (D52): media de los mismos días en años anteriores, en la estación REM más cercana
    (≤30 km) que tenga al menos 5 años con registro completo. null si no hay."""
    from datetime import timedelta

    from ..domain import neighbors as nb
    from ..domain.rem import FULL_DAY_HOURS
    from ..models import ExternalObservation, ExternalStation
    g = owned_gauge(db, user, gauge_id)
    _check_range(date_from, date_to)
    if (date_to - date_from).days > 365:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "La lluvia normal se calcula para períodos de hasta un año.")
    last_year = date_to.year - 1
    for s, k in nb.nearby(db.scalars(select(ExternalStation).where(ExternalStation.active)).all(), g.lat, g.lon):
        q = select(ExternalObservation.observation_date, ExternalObservation.rainfall_mm).where(
            ExternalObservation.station_id == s.id, ExternalObservation.rainfall_mm.is_not(None),
            ExternalObservation.coverage_hours >= FULL_DAY_HOURS,
            ExternalObservation.quality_flag.is_(None) | (ExternalObservation.quality_flag != "AISLADO"),
            ExternalObservation.observation_date < date(last_year + 1, 1, 1) + timedelta(days=366))
        series = {d: mm for d, mm in db.execute(q)}
        n = nb.normal(series, date_from, date_to, 2008, last_year)
        if n:
            return {"station": s.name, "km": round(k, 1), **n}
    return None


@router.get("/analytics/gauge/{gauge_id}/daily", response_model=list[DayOut])
def gauge_daily(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_gauge(db, user, gauge_id)
    _check_range(date_from, date_to)
    obs = {o.observation_date: o for o in _rows(db, gauge_id, date_from, date_to)}
    rows = {k: day_value(MeasurementStatus(o.measurement_status), o.rainfall_mm) for k, o in obs.items()}
    return [DayOut(date=d.day, status=d.status, rainfall_mm=d.mm,
                   qualifier=obs[d.day].reading_qualifier if d.day in obs else None)
            for d in calendar(date_from, date_to, rows)]


@router.get("/analytics/gauge/{gauge_id}/summary", response_model=SummaryOut)
def gauge_summary(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_gauge(db, user, gauge_id)
    _check_range(date_from, date_to)
    rows = {o.observation_date: day_value(MeasurementStatus(o.measurement_status), o.rainfall_mm)
            for o in _rows(db, gauge_id, date_from, date_to)}
    s = summarize(calendar(date_from, date_to, rows))
    return SummaryOut(gauge_id=gauge_id, date_from=date_from, date_to=date_to, label=s.label, **s.__dict__)


@router.get("/analytics/gauge/{gauge_id}/monthly", response_model=list[MonthOut])
def gauge_monthly(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Acumulado observado por mes, con cobertura. Un mes incompleto se marca: no comparar como si fuera completo."""
    owned_gauge(db, user, gauge_id)
    _check_range(date_from, date_to)
    rows = {o.observation_date: day_value(MeasurementStatus(o.measurement_status), o.rainfall_mm)
            for o in _rows(db, gauge_id, date_from, date_to)}
    by_month: dict[str, list] = {}
    for d in calendar(date_from, date_to, rows):
        by_month.setdefault(d.day.strftime("%Y-%m"), []).append(d)
    out = []
    for m, days in by_month.items():
        s = summarize(days)
        out.append(MonthOut(month=m, days_in_period=s.days_in_period, days_with_data=s.days_with_data,
                            days_missing=s.days_missing, days_with_rain=s.days_with_rain,
                            total_observed_mm=s.total_observed_mm, max_daily_mm=s.max_daily_mm,
                            coverage_pct=s.coverage_pct, complete=s.days_missing == 0))
    return out


CSV_COLUMNS = ["observation_date", "rainfall_mm", "measurement_status", "reading_qualifier", "instrument", "pluviometer_id", "pluviometer_code",
               "pluviometer_name", "establishment_name", "latitude", "longitude", "observed_at", "recorded_at",
               "source_type", "validation_status", "comment"]


@router.get("/exports/gauge/{gauge_id}.csv")
def export_csv(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
               user: User = Depends(current_user), db: Session = Depends(get_db)):
    """CSV UTF-8, separador coma, punto decimal, fechas ISO. Días sin dato quedan como MISSING con mm vacío."""
    g: Gauge = owned_gauge(db, user, gauge_id)
    _check_range(date_from, date_to)
    by_day = {o.observation_date: o for o in _rows(db, gauge_id, date_from, date_to)}
    buf = io.StringIO()
    buf.write(f"# pluviometro={g.code}; periodo={date_from}/{date_to}; zona_horaria={g.timezone}; unidad=mm\n")
    w = csv.writer(buf)
    w.writerow(CSV_COLUMNS)
    for d in calendar(date_from, date_to, {k: day_value(MeasurementStatus(v.measurement_status), v.rainfall_mm)
                                           for k, v in by_day.items()}):
        o = by_day.get(d.day)
        w.writerow([d.day.isoformat(), "" if d.mm is None else f"{d.mm:.2f}", d.status.value,
                    (o.reading_qualifier or "") if o else "", g.instrument, g.id, g.code,
                    g.name, g.establishment.name, g.lat, g.lon,
                    o.observed_at.isoformat() if o and o.observed_at else "",
                    o.recorded_at.isoformat() if o else "", o.source_type if o else "",
                    o.validation_status if o else "", (o.comment or "") if o else ""])
    name = f"lluvia_{g.code}_{date_from}_{date_to}.csv"
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{name}"'})
