"""Medidores caseros (lata, balde/botella), "llovió < 1 mm", "rebalsó" y reportes sin medición (D44–D46)."""
from decimal import Decimal

import pytest

from app.domain.rain import RainValueError, container_mm

from .conftest import register

API = "/api/v1"


def gauge(client, h, instrument="RAIN_GAUGE", code="P1", **kw):
    e = client.post(f"{API}/establishments", json={"name": "Campo DEMO"}, headers=h).json()
    r = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": code, "name": "Casco DEMO",
                                           "lat": -33.68, "lon": -65.46, "instrument": instrument, **kw}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def obs(client, h, gid, day, mm="0", **kw):
    return client.post(f"{API}/observations", json={"gauge_id": gid, "observation_date": day, "rainfall_mm": mm, **kw}, headers=h)



def test_conversion_recipiente_no_cilindrico():
    assert container_mm(Decimal("500"), Decimal("30")) == Decimal("7.1")      # 500 ml en un balde de 30 cm de boca
    assert container_mm(Decimal("0"), Decimal("10")) == Decimal("0.0")
    with pytest.raises(RainValueError):
        container_mm(Decimal("100"), Decimal("0"))


def test_tipos_de_medidor(client):
    h = register(client)
    assert gauge(client, h)["instrument"] == "RAIN_GAUGE"
    assert gauge(client, h, "CAN", code="L1")["instrument"] == "CAN"
    e = client.post(f"{API}/establishments", json={"name": "Otro DEMO"}, headers=h).json()
    r = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "B1", "name": "Balde", "lat": -33.68,
                                            "lon": -65.46, "instrument": "CONTAINER"}, headers=h)
    assert r.status_code == 422 and "diámetro" in r.text
    g = gauge(client, h, "CONTAINER", code="B2", orifice_diameter_cm="30")
    assert Decimal(g["orifice_diameter_cm"]) == Decimal("30")


def test_traza_cuenta_como_dia_de_lluvia_con_cero(client):
    h = register(client); g = gauge(client, h, "CAN")
    r = obs(client, h, g["id"], "2026-11-20", "0", reading_qualifier="TRACE")
    assert r.status_code == 201, r.text
    assert r.json()["measurement_status"] == "RECORDED_RAIN" and r.json()["reading_qualifier"] == "TRACE"
    assert obs(client, h, g["id"], "2026-11-21", "3", reading_qualifier="TRACE").status_code == 422
    s = client.get(f"{API}/analytics/gauge/{g['id']}/summary", params={"from": "2026-11-20", "to": "2026-11-20"}, headers=h).json()
    assert s["days_with_rain"] == 1 and Decimal(s["total_observed_mm"]) == 0


def test_rebalse_es_al_menos(client):
    h = register(client, "x@ejemplo.com.ar"); g = gauge(client, h, "CAN")
    assert obs(client, h, g["id"], "2026-11-20", "105", reading_qualifier="OVERFLOW").status_code == 201
    assert obs(client, h, g["id"], "2026-11-21", "0", reading_qualifier="OVERFLOW").status_code == 422
    d = client.get(f"{API}/analytics/gauge/{g['id']}/daily", params={"from": "2026-11-20", "to": "2026-11-20"}, headers=h).json()
    assert d[0]["qualifier"] == "OVERFLOW" and Decimal(d[0]["rainfall_mm"]) == 105
    pub = {x["id"]: x for x in client.get(f"{API}/public/gauges", params={"on": "2026-11-20"}).json()}[g["id"]]
    assert pub["day_qualifier"] == "OVERFLOW" and pub["d7"]["at_least"] is True


def test_reporte_sin_medicion_no_suma(client):
    h = register(client, "y@ejemplo.com.ar"); g = gauge(client, h, "NONE")
    assert obs(client, h, g["id"], "2026-11-20", "12").status_code == 422          # sin medidor: no lleva mm
    r = obs(client, h, g["id"], "2026-11-20", "0", measurement_status="REPORTED_RAIN", reading_qualifier="HEAVY")
    assert r.status_code == 201, r.text
    assert obs(client, h, g["id"], "2026-11-21", "0", measurement_status="REPORTED_DRY").status_code == 201
    assert obs(client, h, g["id"], "2026-11-22", "0", measurement_status="REPORTED_DRY", reading_qualifier="HEAVY").status_code == 422
    assert obs(client, h, g["id"], "2026-11-23", "5", measurement_status="REPORTED_RAIN").status_code == 422
    d = client.get(f"{API}/analytics/gauge/{g['id']}/daily", params={"from": "2026-11-20", "to": "2026-11-21"}, headers=h).json()
    assert [(x["status"], x["rainfall_mm"], x["qualifier"]) for x in d] == [("REPORTED_RAIN", None, "HEAVY"), ("REPORTED_DRY", None, None)]
    s = client.get(f"{API}/analytics/gauge/{g['id']}/summary", params={"from": "2026-11-20", "to": "2026-11-21"}, headers=h).json()
    assert s["days_with_data"] == 0 and s["days_missing"] == 0 and Decimal(s["total_observed_mm"]) == 0
    pub = {x["id"]: x for x in client.get(f"{API}/public/gauges", params={"on": "2026-11-20"}).json()}[g["id"]]
    assert (pub["instrument"], pub["day_status"], pub["day_mm"], pub["day_qualifier"]) == ("NONE", "REPORTED_RAIN", None, "HEAVY")
    assert pub["d7"]["total_mm"] is None and pub["d7"]["days_reported_rain"] == 1
    csv = client.get(f"{API}/exports/gauge/{g['id']}.csv", params={"from": "2026-11-20", "to": "2026-11-20"}, headers=h).text
    assert "2026-11-20,,REPORTED_RAIN,HEAVY,NONE" in csv


def test_con_pluviometro_tambien_puede_reportar_sin_medir(client):
    h = register(client, "z@ejemplo.com.ar"); g = gauge(client, h)
    assert obs(client, h, g["id"], "2026-11-20", "0", measurement_status="REPORTED_RAIN").status_code == 201


def test_red_no_suma_reportes(client):
    h = register(client, "w@ejemplo.com.ar")
    a = gauge(client, h, code="A"); b = gauge(client, h, "NONE", code="B")
    obs(client, h, a["id"], "2026-11-20", "10")
    obs(client, h, b["id"], "2026-11-20", "0", measurement_status="REPORTED_RAIN")
    s = client.get(f"{API}/public/network-summary", params={"from": "2026-11-20", "to": "2026-11-20"}).json()
    assert s["stations_with_data"] == 1 and s["median"] == 10.0
