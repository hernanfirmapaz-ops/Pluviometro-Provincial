"""Tests sobre SQLite en memoria (rápidos, sin Docker). La migración PostGIS se prueba en CI con Postgres."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", "test-secret-de-al-menos-32-caracteres!!")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(eng)
    TestSession = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)
    # Departamentos de San Luis, como los carga la migración 0003.
    from app.domain.territory import read_departments
    from app.models import Territory
    with TestSession() as s:
        s.add_all([Territory(**d) for d in read_departments()]); s.commit()
        # Estaciones REM, como las carga la migración 0004 (sin la serie histórica, para que sea rápido).
        from app.domain.rem import station_rows
        from app.models import ExternalStation
        s.add_all([ExternalStation(**r) for r in station_rows()]); s.commit()

    def _db():
        s = TestSession()
        try:
            yield s
        finally:
            s.close()

    from app import ratelimit
    ratelimit.reset()
    app.dependency_overrides[get_db] = _db
    client = TestClient(app)
    client.session_factory = TestSession
    yield client
    app.dependency_overrides.clear()


def register(client, email="ana@ejemplo.com.ar", name="Ana (DEMO)"):
    r = client.post("/api/v1/auth/register", json={"email": email, "password": "clave-segura-1", "display_name": name})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_gauge(client, h, code="P1", lat=-33.68, lon=-65.46):
    e = client.post("/api/v1/establishments", json={"name": "Campo DEMO"}, headers=h).json()
    r = client.post("/api/v1/gauges", json={"establishment_id": e["id"], "code": code, "name": "Casco DEMO",
                                            "lat": lat, "lon": lon, "location_source": "MAP"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()
