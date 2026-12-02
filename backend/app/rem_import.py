"""Importación de la lluvia diaria de la REM a external_observations (idempotente: correr dos veces no duplica)."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .domain import rem
from .models import ExternalImportRun, ExternalObservation, ExternalStation


def import_rem(db: Session, d1: date, d2: date, fetcher=rem.fetch_station, only: list[str] | None = None) -> ExternalImportRun:
    stations = db.scalars(select(ExternalStation).where(ExternalStation.provider == "REM", ExternalStation.active)).all()
    if only:
        stations = [s for s in stations if s.external_id in only]
    by_ext = {s.external_id: s for s in stations}
    results = rem.fetch_many(list(by_ext), d1, d2, fetcher=fetcher)
    run = ExternalImportRun(provider="REM", date_from=d1, date_to=d2, stations_ok=0, stations_failed=0, rows_new=0,
                            rows_changed=0, rows_discarded=0, detail={"failed": {}, "discarded": []})
    version = f"importación {date.today().isoformat()}"
    # El portal devuelve el día en curso con lo acumulado hasta ahora: solo se guardan días cerrados.
    from .routers.public import today_local
    last_closed = today_local() - timedelta(days=1)
    for ext, res in sorted(results.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
        if isinstance(res, Exception):
            run.stations_failed += 1
            run.detail["failed"][ext] = type(res).__name__
            continue
        run.stations_ok += 1
        st = by_ext[ext]
        have = {o.observation_date: o for o in db.scalars(select(ExternalObservation).where(
            ExternalObservation.station_id == st.id, ExternalObservation.observation_date.between(d1, d2)))}
        for d, mm in res:
            if mm is None or not (d1 <= d <= d2) or d > last_closed:
                continue  # sin dato: no se inventa ni se borra lo que ya había
            if mm > rem.MAX_PLAUSIBLE_DAILY_MM:
                run.rows_discarded += 1
                run.detail["discarded"].append({"station": ext, "date": d.isoformat(), "mm": str(mm)})
                continue
            o = have.get(d)
            if o is None:
                db.add(ExternalObservation(station_id=st.id, observation_date=d, rainfall_mm=mm, source_version=version))
                run.rows_new += 1
            elif Decimal(o.rainfall_mm) != mm:
                o.rainfall_mm, o.source_version = mm, version
                run.rows_changed += 1
    db.add(run)
    db.commit()
    return run
