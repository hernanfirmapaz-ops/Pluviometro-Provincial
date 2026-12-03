"""Mapa de aportes: datos de pluviómetros compartidos, sin login (decisión D17–D20).

Solo pluviómetros con visibilidad PUBLIC_APPROX y estado activo/mantenimiento. Nunca expone coordenadas
exactas, nombre ni correo de personas: solo establecimiento, nombre del pluviómetro y ubicación aproximada.
"""
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..config import settings
from ..db import get_db
import json

from ..domain.privacy import approx_location
from ..domain.territory import SHORT, label_point
from ..domain.rain import REPORTED, MeasurementStatus, calendar, day_value, summarize, summarize_stations
from ..models import Gauge, RainObservation, Territory
from ..schemas import (DayOut, DepartmentSummariesOut, DepartmentSummaryOut, NetworkSummaryOut, Period, PublicGaugeOut,
                       TerritoriesOut, TerritoryOut)

router = APIRouter(prefix="/public", tags=["mapa de aportes (público)"])

PUBLIC_STATUSES = ("ACTIVE", "MAINTENANCE")


def today_local() -> date:
    return datetime.now(ZoneInfo(settings.default_timezone)).date()


def _public_gauges(db: Session) -> list[Gauge]:
    return db.scalars(select(Gauge).options(joinedload(Gauge.establishment))
                      .where(Gauge.visibility == "PUBLIC_APPROX", Gauge.status.in_(PUBLIC_STATUSES))).all()


def _rows_by_gauge(db: Session, ids: list[uuid.UUID], d1: date, d2: date, quals: dict | None = None):
    out: dict[uuid.UUID, dict[date, tuple[MeasurementStatus, Decimal | None]]] = defaultdict(dict)
    if not ids:
        return out
    for o in db.scalars(select(RainObservation).where(RainObservation.gauge_id.in_(ids),
                                                      RainObservation.observation_date.between(d1, d2))):
        out[o.gauge_id][o.observation_date] = day_value(MeasurementStatus(o.measurement_status), o.rainfall_mm)
        if quals is not None and o.reading_qualifier:
            quals.setdefault(o.gauge_id, {})[o.observation_date] = o.reading_qualifier
    return out


def _period(rows, d1: date, d2: date, quals: dict | None = None) -> Period:
    days = calendar(d1, d2, rows)
    s = summarize(days)
    q = quals or {}
    return Period(total_mm=s.total_observed_mm if s.days_with_data else None,
                  days_with_data=s.days_with_data, days_in_period=s.days_in_period,
                  at_least=any(q.get(d.day) == "OVERFLOW" for d in days),
                  days_reported_rain=sum(1 for d in days if d.status == MeasurementStatus.REPORTED_RAIN))


def _public_day(d: date, r: dict) -> tuple[str, Decimal | None]:
    day = calendar(d, d, r)[0]
    if day.status not in (MeasurementStatus.RECORDED_RAIN, MeasurementStatus.RECORDED_ZERO, MeasurementStatus.MISSING,
                          *REPORTED):
        return MeasurementStatus.MISSING.value, None   # rechazados/en revisión no se publican
    return day.status.value, day.mm


@router.get("/gauges", response_model=list[PublicGaugeOut])
def public_gauges(on: date | None = Query(default=None, description="Día de referencia (por defecto hoy en San Luis)"),
                  db: Session = Depends(get_db)):
    ref = on or today_local()
    if ref > today_local():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "La fecha no puede ser futura.")
    gauges = _public_gauges(db)
    ids = [g.id for g in gauges]
    quals: dict = {}
    rows = _rows_by_gauge(db, ids, ref - timedelta(days=29), ref, quals)
    last = {}
    if ids:
        sub = (select(RainObservation.gauge_id, func.max(RainObservation.observation_date).label("d"))
               .where(RainObservation.gauge_id.in_(ids), RainObservation.observation_date <= ref,
                      RainObservation.measurement_status.in_(["RECORDED_RAIN", "RECORDED_ZERO"]))
               .group_by(RainObservation.gauge_id).subquery())
        for o in db.scalars(select(RainObservation).join(sub, (RainObservation.gauge_id == sub.c.gauge_id)
                                                         & (RainObservation.observation_date == sub.c.d))):
            last[o.gauge_id] = o
    names = {t.id: t.name for t in db.scalars(select(Territory).where(Territory.territory_type == "DEPARTMENT"))}
    out = []
    for g in gauges:
        r = rows.get(g.id, {})
        day_status, day_mm = _public_day(ref, r)
        yday = ref - timedelta(days=1)
        yday_status, yday_mm = _public_day(yday, r)
        gq = quals.get(g.id, {})
        lat, lon = approx_location(g.id, g.lat, g.lon)
        lo = last.get(g.id)
        out.append(PublicGaugeOut(
            id=g.id, establishment_name=g.establishment.name, name=g.name, lat=lat, lon=lon, gauge_type=g.gauge_type,
            instrument=g.instrument, day_qualifier=gq.get(ref) if day_status != MeasurementStatus.MISSING.value else None,
            department_id=g.territory_id, department_name=names.get(g.territory_id),
            last_observation_date=lo.observation_date if lo else None, last_rainfall_mm=lo.rainfall_mm if lo else None,
            day_status=day_status, day_mm=day_mm, yday_status=yday_status, yday_mm=yday_mm,
            yday_qualifier=gq.get(yday) if yday_status != MeasurementStatus.MISSING.value else None,
            d7=_period(r, ref - timedelta(days=6), ref, gq), d30=_period(r, ref - timedelta(days=29), ref, gq)))
    return out


@router.get("/gauges/{gauge_id}/daily", response_model=list[DayOut])
def public_daily(gauge_id: uuid.UUID, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
                 db: Session = Depends(get_db)):
    g = db.get(Gauge, gauge_id)
    if not g or g.visibility != "PUBLIC_APPROX" or g.status not in PUBLIC_STATUSES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado.")
    if date_to < date_from or (date_to - date_from).days > 366:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Período inválido (máximo 1 año).")
    quals: dict = {}
    rows = _rows_by_gauge(db, [g.id], date_from, date_to, quals).get(g.id, {})
    q = quals.get(g.id, {})
    return [DayOut(date=d.day, status=d.status, rainfall_mm=d.mm, qualifier=q.get(d.day))
            for d in calendar(date_from, date_to, rows)]


@router.get("/network-summary", response_model=NetworkSummaryOut)
def network_summary(date_from: date = Query(alias="from"), date_to: date = Query(alias="to"), db: Session = Depends(get_db)):
    if date_to < date_from or (date_to - date_from).days > 366:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Período inválido (máximo 1 año).")
    gauges = _public_gauges(db)
    rows = _rows_by_gauge(db, [g.id for g in gauges], date_from, date_to)
    totals = []
    for g in gauges:
        s = summarize(calendar(date_from, date_to, rows.get(g.id, {})))
        if s.days_with_data:
            totals.append(s.total_observed_mm)
    st = summarize_stations(totals)
    return NetworkSummaryOut(date_from=date_from, date_to=date_to, stations_public=len(gauges),
                             stations_with_data=st["n_stations"], mean=st["mean"], median=st["median"],
                             min=st["min"], max=st["max"])


def _check_period(d1: date, d2: date) -> None:
    if d2 < d1 or (d2 - d1).days > 366:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Período inválido (máximo 1 año).")


@router.get("/territories", response_model=TerritoriesOut)
def territories(response: Response, db: Session = Depends(get_db)):
    """Límites de los departamentos (GeoJSON simplificado) para dibujar el mapa."""
    ts = db.scalars(select(Territory).where(Territory.territory_type == "DEPARTMENT").order_by(Territory.name)).all()
    response.headers["Cache-Control"] = "public, max-age=86400"
    src = ts[0].source_name if ts else ""
    return TerritoriesOut(attribution=f"Límites: {src}",
                          territories=[_terr_out(t) for t in ts])


def _terr_out(t: Territory) -> TerritoryOut:
    lat, lon = label_point(json.dumps(t.boundary, sort_keys=True))
    return TerritoryOut(id=t.id, name=t.name, short_name=SHORT.get(t.name, t.name), label_lat=lat, label_lon=lon,
                        seat=t.seat, territory_type=t.territory_type, geometry=t.boundary)


@router.get("/department-summary", response_model=DepartmentSummariesOut)
def department_summary(date_from: date = Query(alias="from"), date_to: date = Query(alias="to"), db: Session = Depends(get_db)):
    """Por departamento: cuántos pluviómetros compartidos hay, cuántos midieron, y mediana/promedio/mín/máx de sus
    acumulados. Nunca suma entre pluviómetros (SDD §5.5)."""
    _check_period(date_from, date_to)
    deps = db.scalars(select(Territory).where(Territory.territory_type == "DEPARTMENT").order_by(Territory.name)).all()
    gauges = _public_gauges(db)
    rows = _rows_by_gauge(db, [g.id for g in gauges], date_from, date_to)
    by_dep: dict = defaultdict(lambda: {"n": 0, "totals": []})
    for g in gauges:
        if not g.territory_id:
            continue
        b = by_dep[g.territory_id]; b["n"] += 1
        s = summarize(calendar(date_from, date_to, rows.get(g.id, {})))
        if s.days_with_data:
            b["totals"].append(s.total_observed_mm)
    out = []
    for t in deps:
        b = by_dep.get(t.id, {"n": 0, "totals": []})
        st = summarize_stations(b["totals"])
        out.append(DepartmentSummaryOut(id=t.id, name=t.name, stations_public=b["n"], stations_with_data=st["n_stations"],
                                        median=st["median"], mean=st["mean"], min=st["min"], max=st["max"]))
    return DepartmentSummariesOut(date_from=date_from, date_to=date_to, departments=out)
