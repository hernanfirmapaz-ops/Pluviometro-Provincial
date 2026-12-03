"""Control contra la REM cercana (D47) y ventana de 9 a 9 h de la importación."""
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from app.domain import neighbors as nb
from app.rem_import import import_rem

from .conftest import register

API = "/api/v1"
INFORME = (Path(__file__).parent / "rem_informe_30-11-2026_real.csv").read_bytes()   # VM 22,90 mm (00→23 h)


def ref(*w):
    return [nb.StationRef("Villa Mercedes", 4.2, [nb.Window(lbl, Decimal(v)) for lbl, v in w])]


def test_comparacion_basica():
    r = nb.compare(Decimal("21"), None, "RAIN_GAUGE", ref(("día", "22.9")))
    assert r["verdict"] == "COINCIDE" and r["rem_mm"] == Decimal("22.9")
    assert nb.compare(Decimal("60"), None, "RAIN_GAUGE", ref(("día", "22.9")))["verdict"] == "DIFERENCIA"
    assert nb.compare(Decimal("8"), None, "RAIN_GAUGE", ref(("día", "0")))["verdict"] == "COINCIDE"   # <10 mm: tolera
    assert nb.compare(Decimal("25"), None, "RAIN_GAUGE", ref(("día", "0")))["verdict"] == "DIFERENCIA"
    assert nb.compare(Decimal("1"), None, "RAIN_GAUGE", [])["verdict"] == "SIN_REFERENCIA"


def test_ventana_que_mejor_explica_la_lectura():
    # Productor anotó con la fecha de hoy la lluvia de anoche: coincide con la ventana 9→9 del día siguiente.
    r = nb.compare(Decimal("30"), None, "RAIN_GAUGE", ref(("día", "0"), ("9 a 9 h que termina al día siguiente", "31")))
    assert r["verdict"] == "COINCIDE" and "siguiente" in r["window"]


def test_mas_margen_para_caseros_y_rebalse():
    assert nb.compare(Decimal("70"), None, "RAIN_GAUGE", ref(("día", "22.9")))["verdict"] == "DIFERENCIA"
    assert nb.compare(Decimal("70"), None, "CAN", ref(("día", "22.9")))["verdict"] == "COINCIDE"
    # Rebalsó con 100: la REM midió 150 → compatible (el valor era un mínimo)
    assert nb.compare(Decimal("100"), "OVERFLOW", "CAN", ref(("día", "150")))["verdict"] == "COINCIDE"
    assert nb.compare(Decimal("0"), "TRACE", "CAN", ref(("día", "0.2")))["verdict"] == "COINCIDE"


def test_importacion_guarda_ventana_9a9(client):
    s = client.session_factory()
    nine = INFORME.replace(b'"Villa Mercedes";22.90;24', b'"Villa Mercedes";22.80;24')
    r = import_rem(s, date(2026, 11, 30), date(2026, 11, 30), fetch_day=lambda d: INFORME, fetch_9to9=lambda d: nine)
    assert r.detail["set_9to9"] == 59
    from app.models import ExternalObservation, ExternalStation
    vm = s.query(ExternalStation).filter_by(external_id="42").one()
    o = s.query(ExternalObservation).filter_by(station_id=vm.id).one()
    assert (Decimal(o.rainfall_mm), Decimal(o.rainfall_9to9_mm), o.coverage_9to9_hours) == (Decimal("22.9"), Decimal("22.8"), 24)
    r = import_rem(s, date(2026, 11, 30), date(2026, 11, 30), fetch_day=lambda d: INFORME, fetch_9to9=lambda d: 1 / 0)
    assert "2026-11-30" in r.detail["failed_9to9"] and r.stations_ok == 1     # la ventana extra no frena el día


def test_endpoint_vecinos(client):
    s = client.session_factory()
    import_rem(s, date(2026, 11, 30), date(2026, 11, 30), fetch_day=lambda d: INFORME)
    h = register(client)
    e = client.post(f"{API}/establishments", json={"name": "Campo DEMO"}, headers=h).json()
    g = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "P1", "name": "Casco DEMO",
                                           "lat": -33.70, "lon": -65.47}, headers=h).json()   # ~4 km de la REM 42
    lejos = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "P2", "name": "Lejos DEMO",
                                               "lat": -34.95, "lon": -66.10}, headers=h).json()
    post = lambda gid, d, mm: client.post(f"{API}/observations", json={"gauge_id": gid, "observation_date": d, "rainfall_mm": mm}, headers=h)
    post(g["id"], "2026-11-30", "21"); post(g["id"], "2026-11-29", "3"); post(lejos["id"], "2026-11-30", "5")
    client.post(f"{API}/observations", json={"gauge_id": g["id"], "observation_date": "2026-11-28", "rainfall_mm": "0",
                                             "measurement_status": "REPORTED_RAIN"}, headers=h)
    r = client.get(f"{API}/analytics/gauge/{g['id']}/neighbors", params={"from": "2026-11-28", "to": "2026-11-30"}, headers=h).json()
    by = {x["date"]: x for x in r}
    assert "2026-11-28" not in by                                     # aviso sin medir: no se compara
    assert by["2026-11-30"]["verdict"] == "COINCIDE" and by["2026-11-30"]["station"] == "Villa Mercedes"
    assert by["2026-11-29"]["verdict"] == "SIN_REFERENCIA"            # la REM no tiene ese día cargado
    r = client.get(f"{API}/analytics/gauge/{lejos['id']}/neighbors", params={"from": "2026-11-30", "to": "2026-11-30"}, headers=h).json()
    assert r[0]["verdict"] in ("SIN_REFERENCIA", "COINCIDE", "DIFERENCIA")
    otro = register(client, "otro@ejemplo.com.ar")
    assert client.get(f"{API}/analytics/gauge/{g['id']}/neighbors", params={"from": "2026-11-30", "to": "2026-11-30"}, headers=otro).status_code == 404


def test_vecinos_en_vivo_para_ayer(client, monkeypatch):
    """La importación llega hasta ayer; con live=1 se pide al portal la ventana 9→9 que falta (una vez cada 15 min)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from app.domain import rem
    calls = []
    monkeypatch.setattr(rem, "fetch_9to9", lambda d: calls.append(d) or INFORME)   # VM 22,90 mm
    nb._LIVE.clear()
    ayer = (datetime.now(ZoneInfo("America/Argentina/San_Luis")).date() - timedelta(days=1)).isoformat()
    h = register(client)
    e = client.post(f"{API}/establishments", json={"name": "Campo DEMO"}, headers=h).json()
    g = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "P1", "name": "Casco DEMO",
                                           "lat": -33.70, "lon": -65.47}, headers=h).json()
    client.post(f"{API}/observations", json={"gauge_id": g["id"], "observation_date": ayer, "rainfall_mm": "24"}, headers=h)
    q = {"from": ayer, "to": ayer}
    assert client.get(f"{API}/analytics/gauge/{g['id']}/neighbors", params=q, headers=h).json()[0]["verdict"] == "SIN_REFERENCIA"
    assert not calls                                                   # sin live no toca el portal
    r = client.get(f"{API}/analytics/gauge/{g['id']}/neighbors", params={**q, "live": 1}, headers=h).json()[0]
    assert r["verdict"] == "COINCIDE" and r["station"] == "Villa Mercedes" and "9 h" in r["window"]
    n = len(calls)
    client.get(f"{API}/analytics/gauge/{g['id']}/neighbors", params={**q, "live": 1}, headers=h)
    assert len(calls) == n                                             # caché de 15 min


def test_lluvia_normal_dominio():
    # 10 años con 3 mm/día en enero → normal de 1–10/1 = 30 mm; 2010 incompleto (5 de 10 días) no cuenta
    s = {}
    for y in range(2008, 2018):
        for d in range(1, 11):
            if y == 2010 and d > 5:
                continue
            s[date(y, 1, d)] = Decimal(3) if y != 2012 else Decimal(6)
    n = nb.normal(s, date(2026, 1, 1), date(2026, 1, 10), 2008, 2025)
    assert n["years"] == 9 and n["first_year"] == 2008 and n["max_mm"] == 60 and n["min_mm"] == 30
    assert n["mean_mm"] == round(Decimal(30 * 8 + 60) / 9, 1)
    assert nb.normal(s, date(2026, 3, 1), date(2026, 3, 10), 2008, 2025) is None      # sin años suficientes
    assert nb.shift_year(date(2024, 2, 29), -1) == date(2023, 2, 28)


def test_endpoint_lluvia_normal(client):
    from app.models import ExternalObservation, ExternalStation
    s = client.session_factory()
    vm = s.query(ExternalStation).filter_by(external_id="42").one()
    for y in range(2015, 2026):
        for d in range(1, 31):
            s.add(ExternalObservation(station_id=vm.id, observation_date=date(y, 11, d), rainfall_mm=Decimal(2),
                                      coverage_hours=24, source_version="test"))
    s.commit()
    h = register(client)
    e = client.post(f"{API}/establishments", json={"name": "Campo DEMO"}, headers=h).json()
    g = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "P1", "name": "Casco DEMO",
                                           "lat": -33.70, "lon": -65.47}, headers=h).json()
    r = client.get(f"{API}/analytics/gauge/{g['id']}/normal", params={"from": "2026-11-01", "to": "2026-11-30"}, headers=h).json()
    assert r["station"] == "Villa Mercedes" and r["years"] == 11 and float(r["mean_mm"]) == 60.0
    assert client.get(f"{API}/analytics/gauge/{g['id']}/normal", params={"from": "2025-01-01", "to": "2026-11-30"}, headers=h).status_code == 422
