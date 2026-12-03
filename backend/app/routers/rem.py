"""Red oficial REM San Luis (Universidad de La Punta): tabla de referencia, serie diaria e importación."""
from __future__ import annotations

import hmac
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Header, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..domain import rem
from ..domain.rain import MeasurementStatus, calendar, status_for, summarize
from ..models import ExternalImportRun, ExternalObservation, ExternalStation, Territory, User
from ..rem_import import import_rem, import_station_csv
from ..schemas import RemDayOut, RemStationsOut
from .admin import admin_user
from .public import today_local

router = APIRouter(tags=["red oficial REM"])
ATTR = rem.catalog()["metadata"]["attribution"]
SERIES = rem.series_summary()


def _clim(ext: str) -> dict:
    """Referencia climática relevada del portal: inicio real de la serie y media anual de años completos, sin valores
    imposibles ni días ≥100 mm sin respaldo de vecinas (docs/REM.md)."""
    r = SERIES.get(ext) or {}
    return {"portal_series_from": r.get("series_from"), "mean_annual_mm": r.get("mean_clean_mm"),
            "full_years": r.get("full_years"), "partial_days_history": r.get("partial_days"),
            "isolated_extremes": sum(1 for e in r.get("extremes", []) if e["class"] in ("aislado", "IMPOSIBLE"))}


def _rows(db: Session, ids, d1: date, d2: date):
    out: dict = defaultdict(dict); flags: dict = defaultdict(dict)
    for o in db.scalars(select(ExternalObservation).where(ExternalObservation.station_id.in_(ids),
                                                          ExternalObservation.observation_date.between(d1, d2))):
        mm = Decimal(o.rainfall_mm)
        out[o.station_id][o.observation_date] = (status_for(mm), mm)
        flags[o.station_id][o.observation_date] = (o.coverage_hours, o.quality_flag)
    return out, flags


@router.get("/public/rem/stations", response_model=RemStationsOut)
def rem_stations(on: date | None = Query(default=None, description="Último día (por defecto hoy en San Luis)"),
                 days: int = Query(default=7, ge=1, le=366), db: Session = Depends(get_db)):
    """Tabla de referencia de las estaciones REM: ubicación, departamento, lluvia del día y del período, último dato
    y desde cuándo hay serie cargada. Un período sin datos devuelve null, nunca 0."""
    d2 = on or today_local(); d1 = d2 - timedelta(days=days - 1)
    sts = db.scalars(select(ExternalStation).where(ExternalStation.provider == "REM")).all()
    deps = {t.id: t.name for t in db.scalars(select(Territory))}
    rows, flags = _rows(db, [s.id for s in sts], d1, d2)
    agg = {sid: (first, last) for sid, first, last in db.execute(
        select(ExternalObservation.station_id, func.min(ExternalObservation.observation_date),
               func.max(ExternalObservation.observation_date)).group_by(ExternalObservation.station_id))}
    last_run = db.scalars(select(ExternalImportRun).where(ExternalImportRun.provider == "REM")
                          .order_by(ExternalImportRun.started_at.desc()).limit(1)).first()
    out = []
    for s in sorted(sts, key=lambda s: s.name):
        r = rows.get(s.id, {})
        summ = summarize(calendar(d1, d2, r))
        day = r.get(d2)
        first, last = agg.get(s.id, (None, None))
        fl = [f for _, f in flags.get(s.id, {}).values() if f]
        out.append({"external_id": s.external_id, "name": s.name, "lat": s.lat, "lon": s.lon,
                    "elevation_m": s.elevation_m, "department_name": deps.get(s.territory_id), "active": s.active,
                    "partial_days": fl.count(rem.FLAG_PARTIAL), "isolated_days": fl.count(rem.FLAG_ISOLATED),
                    "day_mm": day[1] if day else None,
                    "period_mm": summ.total_observed_mm if summ.days_with_data else None,
                    "days_with_data": summ.days_with_data, "days_in_period": summ.days_in_period,
                    "last_data_date": last, "series_from": first, **_clim(s.external_id)})
    return {"provider": "REM", "attribution": ATTR, "date_from": d1, "date_to": d2,
            "last_import_at": last_run.started_at if last_run else None, "stations": out}


@router.get("/public/rem/stations/{external_id}/daily", response_model=list[RemDayOut])
def rem_daily(external_id: str, date_from: date = Query(alias="from"), date_to: date = Query(alias="to"),
              db: Session = Depends(get_db)):
    if date_to < date_from or (date_to - date_from).days > 366:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Período inválido (máximo 1 año).")
    s = db.scalar(select(ExternalStation).where(ExternalStation.provider == "REM", ExternalStation.external_id == external_id))
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado.")
    rows, flags = _rows(db, [s.id], date_from, date_to)
    f = flags.get(s.id, {})
    return [RemDayOut(date=d.day, status=d.status, rainfall_mm=d.mm, coverage_hours=f.get(d.day, (None, None))[0],
                      quality_flag=f.get(d.day, (None, None))[1]) for d in calendar(date_from, date_to, rows.get(s.id, {}))]


def _run_out(r: ExternalImportRun) -> dict:
    return {"started_at": r.started_at, "date_from": r.date_from, "date_to": r.date_to, "stations_ok": r.stations_ok,
            "stations_failed": r.stations_failed, "rows_new": r.rows_new, "rows_changed": r.rows_changed,
            "rows_discarded": r.rows_discarded, "detail": r.detail}


def _authorized(token: str | None, db: Session, authorization: str | None) -> None:
    """Importación: con el token del programador diario (X-Import-Token) o como administrador."""
    if settings.import_token and token and hmac.compare_digest(token, settings.import_token):
        return
    from ..security import user_from_authorization
    u = user_from_authorization(authorization, db)
    if not u or not u.is_admin:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado.")


@router.post("/admin/rem/import")
def rem_import(days: int = Query(default=10, ge=1, le=400), date_from: date | None = Query(default=None, alias="from"),
               db: Session = Depends(get_db), x_import_token: str | None = Header(default=None),
               authorization: str | None = Header(default=None)):
    """Trae `days` días cerrados (hasta ayer, o desde `from`) de las 59 estaciones: un pedido al portal por día.
    Corrige días que la ULP modificó. Para cargar la historia: from=2007-10-16&days=400, repetido por tramos."""
    _authorized(x_import_token, db, authorization)
    if date_from:
        d1 = date_from; d2 = d1 + timedelta(days=days - 1)
    else:
        d2 = today_local() - timedelta(days=1); d1 = d2 - timedelta(days=days - 1)
    return _run_out(import_rem(db, d1, d2, fetch_9to9=rem.fetch_9to9))


@router.get("/admin/rem/runs")
def rem_runs(_: User = Depends(admin_user), db: Session = Depends(get_db)):
    return [_run_out(r) for r in db.scalars(select(ExternalImportRun).order_by(ExternalImportRun.started_at.desc()).limit(20))]


@router.post("/admin/rem/upload")
async def rem_upload(external_id: str = Query(description="N.º de estación REM"), file: UploadFile = File(...),
                     _: User = Depends(admin_user), db: Session = Depends(get_db)):
    """Plan B si el servidor no llega a clima.sanluis.gob.ar: subir el CSV descargado a mano desde el portal."""
    st = db.scalar(select(ExternalStation).where(ExternalStation.provider == "REM", ExternalStation.external_id == external_id))
    if not st:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado.")
    raw = await file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Archivo demasiado grande (máx. 5 MB).")
    if not rem.parse_csv_days(raw):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "No se reconoce el CSV de la REM (columnas Fecha y Precipitación).")
    return _run_out(import_station_csv(db, st, raw))
