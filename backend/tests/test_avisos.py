"""Avisos "llovió cerca tuyo" (D57)."""
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from app import push
from app.domain import neighbors as nb
from app.models import ExternalObservation, ExternalStation, PushSent, PushSubscription

from .conftest import register

API = "/api/v1"
INFORME = (Path(__file__).parent / "rem_informe_30-11-2026_real.csv").read_bytes()   # VM 22,90 mm
NOW_AM = datetime(2026, 12, 1, 7, 30, tzinfo=push.TZ)     # antes de las 9: usa el día de ayer de la REM
NOW_PM = datetime(2026, 12, 1, 10, 0, tzinfo=push.TZ)     # después de las 9: ventana 9→9 de hoy, en vivo


def _setup(client, s, mm_ayer="22.9", hours=24):
    vm = s.query(ExternalStation).filter_by(external_id="42").one()
    s.add(ExternalObservation(station_id=vm.id, observation_date=date(2026, 11, 30), rainfall_mm=Decimal(mm_ayer),
                              coverage_hours=hours, source_version="test"))
    s.commit()
    h = register(client)
    e = client.post(f"{API}/establishments", json={"name": "Campo DEMO"}, headers=h).json()
    g = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "P1", "name": "Casco DEMO",
                                           "lat": -33.70, "lon": -65.47}, headers=h).json()
    client.post(f"{API}/push/subscribe", json={"endpoint": "https://push.example.com/abc",
                                               "keys": {"p256dh": "BPk", "auth": "xx"}}, headers=h)
    return h, g


def test_clave_publica_vapid_estable():
    k = push.public_key_b64()
    assert len(k) == 87 and k == push.public_key_b64()          # P-256 sin comprimir = 65 bytes en base64url


def test_aviso_una_sola_vez_y_no_si_ya_cargo(client):
    s = client.session_factory()
    h, g = _setup(client, s)
    sent = []
    sender = lambda sub, p: sent.append(p) or "ok"
    nb._LIVE.clear()
    r = push.run_alerts(s, NOW_AM, fetch_9to9=lambda d: 1 / 0, sender=sender)
    assert r["users_notified"] == 1 and "Casco DEMO" in sent[0]["title"] and "22,9 mm" in sent[0]["body"]
    assert "Villa Mercedes" in sent[0]["body"]
    push.run_alerts(s, NOW_AM, fetch_9to9=lambda d: 1 / 0, sender=sender)
    assert len(sent) == 1 and s.query(PushSent).count() == 1          # mismo día: no repite
    # Banner en Cargar: ya avisado igual se muestra mientras no cargue
    assert client.get(f"{API}/alerts/nearby", headers=h).status_code == 200
    # Si carga la lectura, al día siguiente no se avisa por la misma lluvia
    client.post(f"{API}/observations", json={"gauge_id": g["id"], "observation_date": "2026-12-01", "rainfall_mm": "20"}, headers=h)
    assert push.rain_nearby(s, _user(s), NOW_AM, lambda d: 1 / 0) == []


def _user(s):
    from app.models import User
    return s.query(User).filter_by(email="ana@ejemplo.com.ar").one()


def test_poca_lluvia_o_dia_incompleto_no_avisa(client):
    s = client.session_factory()
    _setup(client, s, mm_ayer="3")
    assert push.run_alerts(s, NOW_AM, fetch_9to9=lambda d: 1 / 0, sender=lambda *a: "ok")["users_notified"] == 0
    s2 = client.session_factory()
    s2.query(ExternalObservation).delete(); s2.commit()
    vm = s2.query(ExternalStation).filter_by(external_id="42").one()
    s2.add(ExternalObservation(station_id=vm.id, observation_date=date(2026, 11, 30), rainfall_mm=Decimal(30),
                               coverage_hours=10, source_version="test")); s2.commit()
    assert push.run_alerts(s2, NOW_AM, fetch_9to9=lambda d: 1 / 0, sender=lambda *a: "ok")["users_notified"] == 0


def test_despues_de_las_9_usa_la_ventana_de_hoy_y_borra_suscripciones_vencidas(client):
    s = client.session_factory()
    _setup(client, s, mm_ayer="0")
    nb._LIVE.clear()
    r = push.run_alerts(s, NOW_PM, fetch_9to9=lambda d: INFORME, sender=lambda *a: "gone")
    assert r["subscriptions_removed"] == 1 and r["users_notified"] == 0 and s.query(PushSubscription).count() == 0
    assert push.rain_nearby(s, _user(s), NOW_PM, lambda d: INFORME)[0].mm == Decimal("22.9")


def test_vecinos_productores_cuentan(client):
    s = client.session_factory()
    _setup(client, s, mm_ayer="0")
    otro = register(client, "vecino@ejemplo.com.ar")
    e = client.post(f"{API}/establishments", json={"name": "Vecino DEMO"}, headers=otro).json()
    g2 = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "V1", "name": "Vecino DEMO",
                                            "lat": -33.72, "lon": -65.47, "visibility": "PUBLIC_APPROX"}, headers=otro).json()
    client.post(f"{API}/observations", json={"gauge_id": g2["id"], "observation_date": "2026-12-01", "rainfall_mm": "18"}, headers=otro)
    n = push.rain_nearby(s, _user(s), NOW_AM, lambda d: 1 / 0)
    assert len(n) == 1 and n[0].mm == Decimal(18) and "productor" in n[0].source


def test_suscripcion(client):
    h = register(client)
    assert client.get(f"{API}/push/key").json()["public_key"] == push.public_key_b64()
    sub = {"endpoint": "https://push.example.com/x1", "keys": {"p256dh": "a", "auth": "b"}}
    assert client.post(f"{API}/push/subscribe", json=sub, headers=h).status_code == 201
    assert client.post(f"{API}/push/subscribe", json={**sub, "endpoint": "http://inseguro"}, headers=h).status_code == 422
    assert client.post(f"{API}/push/unsubscribe", json={"endpoint": sub["endpoint"]}, headers=h).json()["ok"]
    assert client.post(f"{API}/admin/alerts/run").status_code == 404                # sin token ni admin
