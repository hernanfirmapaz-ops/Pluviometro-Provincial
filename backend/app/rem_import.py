"""Importación de la lluvia diaria de la REM a external_observations.

Fuente: informe por horas del portal (un pedido por día trae las 59 estaciones con las horas registradas). Idempotente:
correr dos veces no duplica; si la ULP corrige un valor, se actualiza; un día sin horas registradas nunca se guarda
(ni se borra lo que ya había). Solo días cerrados (hasta ayer).
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from .domain import rem
from .models import ExternalImportRun, ExternalObservation, ExternalStation


def _new_run(d1: date, d2: date) -> ExternalImportRun:
    return ExternalImportRun(provider="REM", date_from=d1, date_to=d2, stations_ok=0, stations_failed=0, rows_new=0,
                             rows_changed=0, rows_discarded=0, detail={"failed": {}, "discarded": [], "flagged": []})


def _last_closed() -> date:
    from .routers.public import today_local
    return today_local() - timedelta(days=1)


def _upsert(db: Session, run: ExternalImportRun, st: ExternalStation, d: date, mm: Decimal, hours: int | None,
            flag: str | None, version: str, have: dict) -> ExternalObservation:
    o = have.get((st.id, d))
    if o is None:
        o = ExternalObservation(station_id=st.id, observation_date=d, rainfall_mm=mm, coverage_hours=hours,
                                quality_flag=flag, source_version=version)
        db.add(o); have[(st.id, d)] = o
        run.rows_new += 1
    elif Decimal(o.rainfall_mm) != mm or o.coverage_hours != hours or o.quality_flag != flag:
        o.rainfall_mm, o.coverage_hours, o.quality_flag, o.source_version = mm, hours, flag, version
        run.rows_changed += 1
    return o


def import_rem(db: Session, d1: date, d2: date, fetch_day: Callable[[date], bytes] = rem.fetch_day,
               fetch_9to9: Callable[[date], bytes] | None = None) -> ExternalImportRun:
    """Trae día por día [d1, d2] (sin pasar de ayer) para toda la red: el día calendario y, aparte, la ventana de
    9 a 9 h que termina ese día (la de una lectura de la mañana), que se guarda en la misma fila."""
    d2 = min(d2, _last_closed())
    run = _new_run(d1, d2)
    stations = db.scalars(select(ExternalStation).where(ExternalStation.provider == "REM", ExternalStation.active)).all()
    by_key = {rem.name_key(s.name): s for s in stations}
    have = {(o.station_id, o.observation_date): o for o in db.scalars(select(ExternalObservation).where(
        ExternalObservation.station_id.in_([s.id for s in stations]), ExternalObservation.observation_date.between(d1, d2)))}
    version = f"informe por horas {date.today().isoformat()}"
    ok_days = failed_days = 0
    d = d1
    while d <= d2:
        try:
            day = rem.parse_informe(fetch_day(d))
            if not day:
                raise ValueError("respuesta vacía o con otro formato")
        except Exception as e:  # un día caído no frena al resto
            failed_days += 1
            run.detail["failed"][d.isoformat()] = type(e).__name__
            d += timedelta(days=1)
            continue
        ok_days += 1
        coords = {k: (s.lat, s.lon) for k, s in by_key.items()}
        for key, (mm, hours) in day.items():
            st = by_key.get(key)
            if st is None or mm is None or hours <= 0:
                continue                                    # estación desconocida o día sin registros: sin dato
            if mm > rem.MAX_PLAUSIBLE_DAILY_MM:
                run.rows_discarded += 1
                run.detail["discarded"].append({"station": st.external_id, "date": d.isoformat(), "mm": str(mm)})
                continue
            flag = rem.FLAG_PARTIAL if hours < rem.FULL_DAY_HOURS else None
            if mm >= rem.SUSPECT_MM:
                nb = [(*coords[k], v[0], v[1]) for k, v in day.items() if k != key and k in coords]
                if rem.isolated(mm, (st.lat, st.lon), nb):
                    flag = rem.FLAG_ISOLATED
                    run.detail["flagged"].append({"station": st.external_id, "date": d.isoformat(), "mm": str(mm)})
            _upsert(db, run, st, d, mm, hours, flag, version, have)
        if fetch_9to9 is not None:
            try:
                win = rem.parse_informe(fetch_9to9(d))
            except Exception as e:  # la ventana de 9 a 9 es un dato extra: si falla, el día igual queda
                run.detail.setdefault("failed_9to9", {})[d.isoformat()] = type(e).__name__
                win = {}
            for key, (mm9, h9) in win.items():
                st = by_key.get(key)
                o = have.get((st.id, d)) if st else None
                if o is None or mm9 is None or h9 <= 0 or mm9 > rem.MAX_PLAUSIBLE_DAILY_MM:
                    continue
                if o.rainfall_9to9_mm is None or Decimal(o.rainfall_9to9_mm) != mm9 or o.coverage_9to9_hours != h9:
                    o.rainfall_9to9_mm, o.coverage_9to9_hours = mm9, h9
                    run.detail["set_9to9"] = run.detail.get("set_9to9", 0) + 1
        d += timedelta(days=1)
    run.stations_ok, run.stations_failed = ok_days, failed_days   # en esta fuente se cuentan días, no estaciones
    run.detail["unit"] = "días"
    db.add(run)
    db.commit()
    return run


def import_station_csv(db: Session, st: ExternalStation, raw: bytes) -> ExternalImportRun:
    """Carga manual del CSV diario de una estación (plan B). Aplica la regla del cero falso y marca días incompletos."""
    days = rem.parse_csv_days(raw)
    last = _last_closed()
    days = [v for v in days if v.day <= last]
    run = _new_run(days[0].day if days else last, days[-1].day if days else last)
    have = {(o.station_id, o.observation_date): o for o in db.scalars(select(ExternalObservation).where(
        ExternalObservation.station_id == st.id, ExternalObservation.observation_date.between(run.date_from, run.date_to)))}
    version = f"CSV manual {date.today().isoformat()}"
    for v in days:
        if v.mm is None:
            continue
        if v.mm > rem.MAX_PLAUSIBLE_DAILY_MM:
            run.rows_discarded += 1
            run.detail["discarded"].append({"station": st.external_id, "date": v.day.isoformat(), "mm": str(v.mm)})
            continue
        flag = rem.FLAG_PARTIAL if v.complete is False else None
        _upsert(db, run, st, v.day, v.mm, None, flag, version, have)
    run.stations_ok = 1
    db.add(run)
    db.commit()
    return run
