"""REM San Luis: formatos reales del portal, ceros falsos, cobertura horaria, control contra vecinas, API y permisos.
Los archivos de prueba son respuestas reales del portal guardadas el 02/12/2026."""
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.domain import rem
from app.domain.territory import locate_department, read_departments
from app.rem_import import import_rem
from app.routers.public import today_local

from .conftest import register

HERE = Path(__file__).parent
CSV42 = (HERE / "rem_42_real_cp1252.csv").read_bytes()          # 10/11–02/12/2026, estación 42
SLA = (HERE / "sla_63_real_cp1252.csv").read_bytes()             # estación de San Luis Agua (sin temperatura)
INFORME = (HERE / "rem_informe_30-11-2026_real.csv").read_bytes()  # 30/11/2026 00→23 h, toda la red
D = date(2026, 11, 30)


# ── catálogo ──────────────────────────────────────────────────────────────────────────────────────────────
def test_catalogo_59_estaciones_dentro_de_san_luis_con_altura():
    st = rem.catalog()["stations"]
    assert len(st) == 59 and len({s["id"] for s in st}) == 59
    assert all(locate_department(s["lat"], s["lon"]) for s in st)
    alt = {s["name"]: s["elevation_m"] for s in st}
    assert alt["Villa Mercedes"] == 486 and alt["Filo-Merlo"] == 2110 and alt["AgroZAL"] is None


def test_ciudades_en_su_departamento():
    names = {d["id"]: d["name"] for d in read_departments()}
    by = {s["name"]: names[locate_department(s["lat"], s["lon"])] for s in rem.catalog()["stations"]}
    assert "Pedernera" in by["Villa Mercedes"]
    assert by["Aeropuerto San Luis"] == "Juan Martín de Pueyrredón"
    assert by["Merlo"] == "Junín" and by["Concarán"] == "Chacabuco" and by["Anchorena"] == "Gobernador Dupuy"


# ── CSV diario por estación ─────────────────────────────────────────────────────────────────────────────
def test_csv_real_dia_primero():
    rows = dict(rem.parse_csv(CSV42))
    assert rows[date(2026, 11, 13)] == Decimal("17.30")
    assert rows[date(2026, 12, 1)] == Decimal("0.00")      # 01/12 = 1 de diciembre, con temperaturas: cero real
    assert date(2026, 1, 12) not in rows


def test_cero_sin_temperaturas_es_cero_falso():
    """El portal devuelve "0.00;;;" en días sin registros (antes de instalar la estación, cortes, día en curso)."""
    v = {x.day: x for x in rem.parse_csv_days(CSV42)}
    assert v[date(2026, 12, 2)].mm is None and v[date(2026, 12, 2)].complete is False
    raw = '"Fecha";"Precipitación";"Temp Max";"Temp Min";"Temp Med"\n18/10/2009 00:00:00;0.00;;;\n19/11/2015 00:00:00;14.10;;;\n' \
          '20/11/2015 00:00:00;0.00;25.0;10.0;17.0\n'
    v = {x.day: x for x in rem.parse_csv_days(raw)}
    assert v[date(2009, 10, 18)].mm is None                                   # cero falso
    assert v[date(2015, 11, 19)].mm == Decimal("14.10") and not v[date(2015, 11, 19)].complete  # lluvia de día parcial
    assert v[date(2015, 11, 20)].mm == Decimal("0.00") and v[date(2015, 11, 20)].complete


def test_estacion_sin_temperatura_conserva_ceros():
    rows = dict(rem.parse_csv(SLA))
    assert rows[date(2026, 11, 30)] == Decimal("0.00") and rows[date(2026, 12, 1)] is None


@pytest.mark.parametrize("raw", ["-", "s/d", "NULL", "abc", "-3"])
def test_valores_invalidos(raw):
    assert rem.parse_csv(f'"Fecha";"Precipitación"\n10/11/2026 00:00:00;{raw}\n') == [(date(2026, 11, 10), None)]


def test_historia_42_sin_ceros_falsos_y_coincide_con_el_portal():
    h = dict(rem.history_42())
    assert h[date(2009, 10, 20)] is None and h[date(2012, 2, 22)] is None   # días sin ninguna hora registrada
    assert sum(1 for v in h.values() if v is not None) == 6955 - 32
    live = dict(rem.parse_csv(CSV42))
    assert all(h[d] == v for d, v in live.items() if d <= date(2026, 11, 21))


# ── informe por horas (toda la red) ─────────────────────────────────────────────────────────────────────
def test_informe_real_toda_la_red_con_horas():
    day = rem.parse_informe(INFORME)
    assert len(day) == 59
    assert day["villa mercedes"] == (Decimal("22.90"), 24)
    assert day["filo-merlo"] == (Decimal("5.30"), 1)
    assert day["concaran"][1] == 24 and day["desaguadero"][1] == 20
    assert {rem.name_key(s["name"]) for s in rem.catalog()["stations"]} == set(day)


def _informe(changes: dict) -> bytes:
    out = []
    for line in INFORME.decode("cp1252").split("\r\n"):
        name = line.split(";")[0].strip('"')
        if name in changes:
            mm, h = changes[name]
            parts = line.split(";"); parts[1], parts[2] = mm, h; line = ";".join(parts)
        out.append(line)
    return "\r\n".join(out).encode("cp1252")


def test_importacion_por_dia_idempotente_con_cobertura(client):
    s = client.session_factory()
    r = import_rem(s, D, D, fetch_day=lambda d: INFORME)
    assert (r.stations_ok, r.stations_failed, r.rows_new) == (1, 0, 59)
    from app.models import ExternalObservation, ExternalStation
    st = {x.name: x.id for x in s.query(ExternalStation)}
    obs = {o.station_id: o for o in s.query(ExternalObservation)}
    assert obs[st["Filo-Merlo"]].quality_flag == "PARCIAL" and obs[st["Filo-Merlo"]].coverage_hours == 1
    assert obs[st["Desaguadero"]].quality_flag is None                       # 20 h: completo
    assert (import_rem(s, D, D, fetch_day=lambda d: INFORME).rows_new, ) == (0, )
    r = import_rem(s, D, D, fetch_day=lambda d: _informe({"Villa Mercedes": ("23.10", "24")}))
    assert (r.rows_new, r.rows_changed) == (0, 1)


def test_sin_horas_no_se_guarda_ni_borra(client):
    s = client.session_factory()
    import_rem(s, D, D, fetch_day=lambda d: INFORME)
    r = import_rem(s, D, D, fetch_day=lambda d: _informe({"Villa Mercedes": ("0.00", "0")}))
    assert r.rows_changed == 0                                               # sigue el 22,90 anterior


def test_extremos_imposible_y_aislado(client):
    s = client.session_factory()
    fake = _informe({"Villa Mercedes": ("250.00", "24"), "Bajada Nueva": ("98302.50", "7")})
    r = import_rem(s, D, D, fetch_day=lambda d: fake)
    assert r.rows_discarded == 1 and r.detail["discarded"][0]["station"] == "3"
    assert [f["station"] for f in r.detail["flagged"]] == ["42"]             # vecinas con 10–23 mm: sin respaldo
    fake2 = _informe({"Villa Mercedes": ("250.00", "24"), "Villa Reynolds": ("120.00", "24")})
    r = import_rem(s, D, D, fetch_day=lambda d: fake2)
    assert r.detail["flagged"] == []                                         # Villa Reynolds (10 km) lo respalda


def test_dia_en_curso_y_dias_caidos(client, monkeypatch):
    import app.routers.public as pub
    monkeypatch.setattr(pub, "today_local", lambda: date(2026, 12, 2))
    s = client.session_factory()

    def fetch(d):
        if d == date(2026, 11, 29):
            raise TimeoutError()
        return INFORME
    r = import_rem(s, date(2026, 11, 29), date(2026, 12, 2), fetch_day=fetch)
    assert r.date_to == date(2026, 12, 1)                                    # hoy viene parcial: no se pide
    assert (r.stations_ok, r.stations_failed) == (2, 1) and "2026-11-29" in r.detail["failed"]


# ── API ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_tabla_de_referencia(client):
    s = client.session_factory()
    import_rem(s, D, D, fetch_day=lambda d: INFORME)
    b = client.get("/api/v1/public/rem/stations", params={"on": "2026-11-30", "days": 7}).json()
    by = {x["external_id"]: x for x in b["stations"]}
    assert len(by) == 59 and "Universidad de La Punta" in b["attribution"]
    vm = by["42"]
    assert Decimal(vm["day_mm"]) == Decimal("22.9") and vm["days_with_data"] == 1 and vm["elevation_m"] == 486
    assert (vm["portal_series_from"], vm["mean_annual_mm"], vm["full_years"]) == ("2007-10-16", 605, 15)
    assert by["89"]["partial_days"] == 1 and by["89"]["mean_annual_mm"] is None
    assert by["3"]["isolated_extremes"] == 1 and by["5"]["isolated_extremes"] == 8   # Bajada Nueva, Batavia
    assert by["47"]["portal_series_from"] == "2012-03-01"                    # El Trapiche: instalada en 2012


def test_serie_diaria_con_cobertura(client):
    s = client.session_factory()
    import_rem(s, D, D, fetch_day=lambda d: INFORME)
    d = client.get("/api/v1/public/rem/stations/89/daily", params={"from": "2026-11-29", "to": "2026-11-30"}).json()
    assert d[0]["status"] == "MISSING" and d[0]["rainfall_mm"] is None
    assert d[1]["coverage_hours"] == 1 and d[1]["quality_flag"] == "PARCIAL"
    assert client.get("/api/v1/public/rem/stations/999/daily", params={"from": "2026-11-12", "to": "2026-11-14"}).status_code == 404


def test_importar_requiere_admin_o_token(client, monkeypatch):
    from app.config import settings
    import app.routers.rem as rr
    assert client.post("/api/v1/admin/rem/import").status_code == 404
    h = register(client)
    assert client.post("/api/v1/admin/rem/import", headers=h).status_code == 404
    monkeypatch.setattr(settings, "import_token", "t" * 40)
    assert client.post("/api/v1/admin/rem/import", headers={"X-Import-Token": "malo"}).status_code == 404
    calls = []
    monkeypatch.setattr(rr, "import_rem", lambda db, d1, d2, **kw: calls.append((d1, d2)) or rr.ExternalImportRun(
        provider="REM", date_from=d1, date_to=d2, stations_ok=3, stations_failed=0, rows_new=0, rows_changed=0,
        rows_discarded=0, detail={}))
    r = client.post("/api/v1/admin/rem/import", params={"days": 3}, headers={"X-Import-Token": "t" * 40})
    y = today_local() - timedelta(days=1)
    assert r.status_code == 200 and calls == [(y - timedelta(days=2), y)]
    r = client.post("/api/v1/admin/rem/import", params={"from": "2007-10-16", "days": 400}, headers={"X-Import-Token": "t" * 40})
    assert calls[-1] == (date(2007, 10, 16), date(2007, 10, 16) + timedelta(days=399))


def test_subir_csv_a_mano_solo_admin(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "admin_emails", "hernan@ejemplo.com.ar")
    files = {"file": ("rem.csv", CSV42, "text/csv")}
    h = register(client)
    assert client.post("/api/v1/admin/rem/upload", params={"external_id": "42"}, files=files, headers=h).status_code == 404
    ha = register(client, "hernan@ejemplo.com.ar", "Hernán DEMO")
    r = client.post("/api/v1/admin/rem/upload", params={"external_id": "42"}, files=files, headers=ha)
    assert r.status_code == 200 and r.json()["rows_new"] == 22, r.text      # 10/11–01/12; el 02/12 es cero falso
    bad = client.post("/api/v1/admin/rem/upload", params={"external_id": "42"}, files={"file": ("x.csv", b"a,b\n1,2\n", "text/csv")}, headers=ha)
    assert bad.status_code == 422
    assert client.post("/api/v1/admin/rem/upload", params={"external_id": "999"}, files=files, headers=ha).status_code == 404
