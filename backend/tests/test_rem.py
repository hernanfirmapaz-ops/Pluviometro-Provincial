"""REM San Luis: catálogo, parser oficial, importación idempotente, tabla de referencia y permisos."""
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.domain import rem
from app.domain.territory import read_departments, locate_department
from app.rem_import import import_rem
from app.routers.public import today_local
from .conftest import register

SAMPLE = (Path(__file__).parent / "rem_muestra_cp1252.csv").read_bytes()


def test_catalogo_59_estaciones_todas_dentro_de_san_luis():
    st = rem.catalog()["stations"]
    assert len(st) == 59 and len({s["id"] for s in st}) == 59
    assert all(locate_department(s["lat"], s["lon"]) for s in st)


def test_ciudades_en_su_departamento():
    names = {d["id"]: d["name"] for d in read_departments()}
    by = {s["name"]: names[locate_department(s["lat"], s["lon"])] for s in rem.catalog()["stations"]}
    assert "Pedernera" in by["Villa Mercedes"]
    assert by["Aeropuerto San Luis"] == "Juan Martín de Pueyrredón"
    assert by["Merlo"] == "Junín" and by["Concarán"] == "Chacabuco" and by["Anchorena"] == "Gobernador Dupuy"


def test_parser_cp1252_vacio_es_sin_dato_no_cero():
    rows = dict(rem.parse_csv(SAMPLE))
    assert rows[date(2026, 11, 12)] == Decimal("2.00")
    assert rows[date(2026, 11, 13)] is None          # vacío = sin dato
    assert rows[date(2026, 11, 10)] == Decimal("0.00")  # 0 informado = 0 medido


@pytest.mark.parametrize("raw", ["-", "s/d", "NULL", "abc", "-3"])
def test_parser_valores_invalidos(raw):
    csv = f'"Fecha","Precipitación"\n"11/10/2026 00:00:00","{raw}"\n'
    assert rem.parse_csv(csv) == [(date(2026, 11, 10), None)]


def test_historia_villa_mercedes():
    h = rem.history_42()
    assert h[0][0] == date(2007, 10, 16) and len(h) == 6977


def _fake(data: dict):
    def f(ext, d1, d2):
        if ext not in data:
            raise TimeoutError("sin respuesta")
        return data[ext]
    return f


def test_importacion_idempotente_corrige_y_descarta(client):
    s = client.session_factory()
    d1, d2 = date(2026, 11, 10), date(2026, 11, 20)
    imp = lambda data: import_rem(s, d1, d2, fetcher=_fake(data), only=["42", "1"])
    r = imp({"42": SAMPLE})
    assert (r.stations_ok, r.stations_failed, r.rows_new) == (1, 1, 10)  # 11 días, 1 sin dato
    r = imp({"42": SAMPLE})
    assert (r.rows_new, r.rows_changed) == (0, 0)
    fixed = SAMPLE.replace(b'"45.0"', b'"46.5"').replace(b'"18.0"', b'"999"')
    r = imp({"42": fixed})
    assert r.rows_changed == 1 and r.rows_discarded == 1
    assert r.detail["discarded"][0]["mm"] == "999.00"


def test_tabla_referencia_publica(client):
    s = client.session_factory()
    import_rem(s, date(2026, 11, 10), date(2026, 11, 20), fetcher=_fake({"42": SAMPLE}), only=["42"])
    r = client.get("/api/v1/public/rem/stations", params={"on": "2026-11-20", "days": 7})
    assert r.status_code == 200
    b = r.json()
    assert len(b["stations"]) == 59 and "Universidad de La Punta" in b["attribution"]
    vm = next(x for x in b["stations"] if x["external_id"] == "42")
    assert Decimal(vm["day_mm"]) == Decimal("45") and Decimal(vm["period_mm"]) == Decimal("83.20")
    assert vm["days_with_data"] == 7 and vm["days_in_period"] == 7  # 14–20/11, todos con dato
    otra = next(x for x in b["stations"] if x["external_id"] == "1")
    assert otra["period_mm"] is None and otra["day_mm"] is None and otra["series_from"] is None


def test_serie_diaria_publica_distingue_sin_dato(client):
    s = client.session_factory()
    import_rem(s, date(2026, 11, 10), date(2026, 11, 20), fetcher=_fake({"42": SAMPLE}), only=["42"])
    d = client.get("/api/v1/public/rem/stations/42/daily", params={"from": "2026-11-12", "to": "2026-11-14"}).json()
    assert [x["status"] for x in d] == ["RECORDED_RAIN", "MISSING", "RECORDED_ZERO"]
    assert d[1]["rainfall_mm"] is None
    assert client.get("/api/v1/public/rem/stations/999/daily", params={"from": "2026-11-12", "to": "2026-11-14"}).status_code == 404


def test_importar_requiere_admin_o_token(client, monkeypatch):
    from app import rem_import as ri
    from app.config import settings
    assert client.post("/api/v1/admin/rem/import").status_code == 404
    h = register(client)
    assert client.post("/api/v1/admin/rem/import", headers=h).status_code == 404
    monkeypatch.setattr(settings, "import_token", "t" * 40)
    assert client.post("/api/v1/admin/rem/import", headers={"X-Import-Token": "malo"}).status_code == 404
    calls = []
    import app.routers.rem as rr
    monkeypatch.setattr(rr, "import_rem", lambda db, d1, d2: calls.append((d1, d2)) or ri.ExternalImportRun(
        provider="REM", date_from=d1, date_to=d2, stations_ok=59, stations_failed=0, rows_new=0, rows_changed=0,
        rows_discarded=0, detail={}))
    r = client.post("/api/v1/admin/rem/import", params={"days": 3}, headers={"X-Import-Token": "t" * 40})
    assert r.status_code == 200 and calls == [(today_local() - timedelta(days=2), today_local())]


def test_periodo_con_dia_sin_dato_no_cuenta_como_cero(client):
    s = client.session_factory()
    import_rem(s, date(2026, 11, 10), date(2026, 11, 20), fetcher=_fake({"42": SAMPLE}), only=["42"])
    b = client.get("/api/v1/public/rem/stations", params={"on": "2026-11-14", "days": 3}).json()
    vm = next(x for x in b["stations"] if x["external_id"] == "42")
    assert (vm["days_with_data"], vm["days_in_period"], Decimal(vm["period_mm"])) == (2, 3, Decimal("2.00"))


def test_subir_csv_a_mano_solo_admin(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "admin_emails", "hernan@ejemplo.com.ar")
    files = {"file": ("rem.csv", SAMPLE, "text/csv")}
    h = register(client)
    assert client.post("/api/v1/admin/rem/upload", params={"external_id": "42"}, files=files, headers=h).status_code == 404
    ha = register(client, "hernan@ejemplo.com.ar", "Hernán DEMO")
    r = client.post("/api/v1/admin/rem/upload", params={"external_id": "42"}, files=files, headers=ha)
    assert r.status_code == 200 and r.json()["rows_new"] == 10, r.text
    bad = client.post("/api/v1/admin/rem/upload", params={"external_id": "42"}, files={"file": ("x.csv", b"a,b\n1,2\n", "text/csv")}, headers=ha)
    assert bad.status_code == 422
    assert client.post("/api/v1/admin/rem/upload", params={"external_id": "999"}, files=files, headers=ha).status_code == 404
