"""Criterios de aceptación del MVP (SDD §19) cubiertos en Fase 1."""
import uuid

from .conftest import make_gauge, register

API = "/api/v1"


def obs(client, h, gid, day, mm, **kw):
    return client.post(f"{API}/observations", json={"gauge_id": gid, "observation_date": day,
                                                    "rainfall_mm": mm, **kw}, headers=h)


def test_c1_registro_login_y_me(client):
    register(client)
    r = client.post(f"{API}/auth/login", json={"email": "ANA@ejemplo.com.ar", "password": "clave-segura-1"})
    assert r.status_code == 200
    me = client.get(f"{API}/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.json()["email"] == "ana@ejemplo.com.ar"
    assert client.post(f"{API}/auth/login", json={"email": "ana@ejemplo.com.ar", "password": "mala"}).status_code == 401
    assert client.post(f"{API}/auth/register", json={"email": "ana@ejemplo.com.ar", "password": "otra-clave-1",
                                                     "display_name": "Otra"}).status_code == 409


def test_refresh_no_acepta_access_token(client):
    h = register(client)
    tok = h["Authorization"].split()[1]
    assert client.post(f"{API}/auth/refresh", json={"refresh_token": tok}).status_code == 401


def test_c2_pluviometro_con_coordenadas(client):
    h = register(client)
    g = make_gauge(client, h)
    assert g["warnings"] == []
    far = make_gauge(client, h, code="P2", lat=-34.6, lon=-58.4)  # Buenos Aires
    assert far["warnings"], "debe advertir ubicación fuera de la región"
    e = client.get(f"{API}/establishments", headers=h).json()[0]
    bad = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "X", "name": "X",
                                             "lat": 120, "lon": 0}, headers=h)
    assert bad.status_code == 422


def test_c3_cargar_12_4_y_consultar(client):
    h = register(client)
    g = make_gauge(client, h)
    r = obs(client, h, g["id"], "2026-12-01", "12,4")
    assert r.status_code == 201 and r.json()["rainfall_mm"] == "12.40"
    assert r.json()["measurement_status"] == "RECORDED_RAIN"
    lst = client.get(f"{API}/gauges/{g['id']}/observations?from=2026-12-01&to=2026-12-01", headers=h).json()
    assert lst[0]["rainfall_mm"] == "12.40"


def test_c4_c5_cero_distinto_de_faltante(client):
    h = register(client)
    g = make_gauge(client, h)
    obs(client, h, g["id"], "2026-12-01", 5)
    z = obs(client, h, g["id"], "2026-12-02", 0)
    assert z.json()["measurement_status"] == "RECORDED_ZERO"
    daily = client.get(f"{API}/analytics/gauge/{g['id']}/daily?from=2026-12-01&to=2026-12-03", headers=h).json()
    assert [d["status"] for d in daily] == ["RECORDED_RAIN", "RECORDED_ZERO", "MISSING"]
    assert daily[2]["rainfall_mm"] is None
    s = client.get(f"{API}/analytics/gauge/{g['id']}/summary?from=2026-12-01&to=2026-12-03", headers=h).json()
    assert s["days_with_data"] == 2 and s["days_missing"] == 1 and s["total_observed_mm"] == "5.00"
    assert s["label"] == "Acumulado observado: 5 mm · 2/3 días con dato"


def test_estado_incoherente_rechazado(client):
    h = register(client)
    g = make_gauge(client, h)
    assert obs(client, h, g["id"], "2026-12-01", 3, measurement_status="RECORDED_ZERO").status_code == 422
    assert obs(client, h, g["id"], "2026-12-01", 0, measurement_status="MISSING").status_code == 422
    assert obs(client, h, g["id"], "2026-12-01", "-2").status_code == 422


def test_c6_sin_acceso_a_datos_ajenos(client):
    ha = register(client, "a@ejemplo.com.ar")
    hb = register(client, "b@ejemplo.com.ar")
    g = make_gauge(client, ha)
    o = obs(client, ha, g["id"], "2026-12-01", 8).json()
    for url in [f"/gauges/{g['id']}", f"/observations/{o['id']}", f"/observations/{o['id']}/revisions",
                f"/gauges/{g['id']}/observations?from=2026-12-01&to=2026-12-01",
                f"/analytics/gauge/{g['id']}/summary?from=2026-12-01&to=2026-12-01",
                f"/exports/gauge/{g['id']}.csv?from=2026-12-01&to=2026-12-01",
                f"/gauges/{uuid.uuid4()}"]:
        assert client.get(API + url, headers=hb).status_code == 404, url
    assert obs(client, hb, g["id"], "2026-12-02", 1).status_code == 404
    assert client.post(f"{API}/observations/{o['id']}/corrections", json={"rainfall_mm": 1, "reason": "hack"},
                       headers=hb).status_code == 404
    assert client.get(f"{API}/gauges", headers=hb).json() == []
    assert client.get(f"{API}/gauges").status_code == 401


def test_c7_conflicto_mismo_dia(client):
    h = register(client)
    g = make_gauge(client, h)
    obs(client, h, g["id"], "2026-12-01", 8)
    r = obs(client, h, g["id"], "2026-12-01", 9)
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "DUPLICATE_DAY"
    assert r.json()["detail"]["existing"]["rainfall_mm"] == "8.00"


def test_c8_correccion_preserva_original(client):
    h = register(client)
    g = make_gauge(client, h)
    o = obs(client, h, g["id"], "2026-12-01", 8).json()
    c = client.post(f"{API}/observations/{o['id']}/corrections",
                    json={"rainfall_mm": "18", "reason": "Error de tipeo"}, headers=h)
    assert c.status_code == 200 and c.json()["rainfall_mm"] == "18.00"
    revs = client.get(f"{API}/observations/{o['id']}/revisions", headers=h).json()
    assert [r["revision_number"] for r in revs] == [1, 2]
    assert revs[1]["previous_payload"]["rainfall_mm"] == "8.00"
    assert revs[1]["new_payload"]["rainfall_mm"] == "18.00"
    assert revs[1]["reason"] == "Error de tipeo" and revs[1]["changed_by_user_id"] and revs[1]["changed_at"]


def test_rechazo_conserva_y_no_computa(client):
    h = register(client)
    g = make_gauge(client, h)
    o = obs(client, h, g["id"], "2026-12-01", 80).json()
    client.post(f"{API}/observations/{o['id']}/reject", json={"reason": "Pluviómetro volcado"}, headers=h)
    s = client.get(f"{API}/analytics/gauge/{g['id']}/summary?from=2026-12-01&to=2026-12-01", headers=h).json()
    assert s["total_observed_mm"] == "0" or s["total_observed_mm"] == "0.00"
    assert s["days_with_data"] == 0
    assert client.get(f"{API}/observations/{o['id']}", headers=h).json()["measurement_status"] == "REJECTED"


def test_valor_extremo_pide_confirmacion(client):
    h = register(client)
    g = make_gauge(client, h)
    r = obs(client, h, g["id"], "2026-12-01", 350)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "EXTREME_VALUE"
    assert obs(client, h, g["id"], "2026-12-01", 350, confirm_extreme=True).status_code == 201


def test_c11_idempotencia_offline(client):
    h = register(client)
    g = make_gauge(client, h)
    op = str(uuid.uuid4())
    a = obs(client, h, g["id"], "2026-12-01", 4, client_operation_id=op)
    b = obs(client, h, g["id"], "2026-12-01", 4, client_operation_id=op)  # reintento
    assert a.status_code == 201 and b.status_code == 200 and a.json()["id"] == b.json()["id"]
    assert len(client.get(f"{API}/gauges/{g['id']}/observations?from=2026-12-01&to=2026-12-01", headers=h).json()) == 1


def test_c9_csv(client):
    h = register(client)
    g = make_gauge(client, h)
    obs(client, h, g["id"], "2026-12-01", "12,4")
    obs(client, h, g["id"], "2026-12-02", 0)
    r = client.get(f"{API}/exports/gauge/{g['id']}.csv?from=2026-12-01&to=2026-12-03", headers=h)
    lines = r.text.strip().splitlines()
    assert lines[0].startswith("# pluviometro=P1") and "unidad=mm" in lines[0]
    assert lines[1].split(",")[:3] == ["observation_date", "rainfall_mm", "measurement_status"]
    assert lines[2].startswith("2026-12-01,12.40,RECORDED_RAIN")
    assert lines[3].startswith("2026-12-02,0.00,RECORDED_ZERO")
    assert lines[4].startswith("2026-12-03,,MISSING"), "faltante vacío, nunca 0"


def test_resumen_mensual_con_cobertura(client):
    h = register(client)
    g = make_gauge(client, h)
    obs(client, h, g["id"], "2026-10-31", 4)
    obs(client, h, g["id"], "2026-11-01", 10)
    obs(client, h, g["id"], "2026-11-02", 0)
    m = client.get(f"{API}/analytics/gauge/{g['id']}/monthly?from=2026-10-31&to=2026-11-30", headers=h).json()
    assert [x["month"] for x in m] == ["2026-10", "2026-11"]
    assert m[0]["days_in_period"] == 1 and m[0]["complete"] is True and m[0]["total_observed_mm"] == "4.00"
    assert m[1]["days_with_data"] == 2 and m[1]["days_missing"] == 28 and m[1]["complete"] is False
    assert m[1]["total_observed_mm"] == "10.00"
    hb = register(client, "otro@ejemplo.com.ar")
    assert client.get(f"{API}/analytics/gauge/{g['id']}/monthly?from=2026-11-01&to=2026-11-30", headers=hb).status_code == 404


def test_editar_y_mover_pluviometro_queda_auditado(client):
    h = register(client)
    g = make_gauge(client, h)
    assert g["establishment_name"] == "Campo DEMO"
    r = client.patch(f"{API}/gauges/{g['id']}", json={"name": "Casco nuevo", "lat": -33.70, "lon": -65.50,
                                                      "location_source": "GPS", "location_accuracy_m": 8}, headers=h)
    assert r.status_code == 200 and r.json()["name"] == "Casco nuevo" and r.json()["lat"] == -33.70
    assert r.json()["location_accuracy_m"] == 8
    r2 = client.patch(f"{API}/gauges/{g['id']}", json={"lat": -33.71}, headers=h).json()
    assert r2["location_accuracy_m"] is None
    assert client.patch(f"{API}/gauges/{g['id']}", json={"lat": 200}, headers=h).status_code == 422
    hb = register(client, "otro@ejemplo.com.ar")
    assert client.patch(f"{API}/gauges/{g['id']}", json={"name": "x"}, headers=hb).status_code == 404
