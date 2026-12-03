"""E2E: tabla de referencia y capa de la red oficial REM San Luis en el mapa público.

Requiere API en :8000 (Postgres con la migración 0004), `npx vite preview --port 4173` y DATABASE_URL.
Inserta 2 días de prueba en la estación 1 (Alto Pelado) para no depender de la fecha del servidor.
"""
import os, subprocess, sys, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import sqlalchemy as sa
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
BACKEND = os.path.join(os.path.dirname(__file__), "..", "backend")
tag = uuid.uuid4().hex[:6]
hoy = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()

eng = sa.create_engine(os.environ["DATABASE_URL"])
with eng.begin() as c:
    c.execute(sa.text("delete from external_observations where observation_date < '2002-01-01'"))  # restos DEMO de corridas previas
    sid = c.execute(sa.text("select id from external_stations where provider='REM' and external_id='1'")).scalar_one()
    for n, mm in ((0, 7.4), (2, 21.6)):
        c.execute(sa.text("""insert into external_observations (id, station_id, observation_date, rainfall_mm, data_kind, source_version)
                             values (gen_random_uuid(), :s, :d, :mm, 'GAUGE_OBSERVED', 'e2e DEMO')
                             on conflict (station_id, observation_date) do update set rainfall_mm = excluded.rainfall_mm"""),
                  {"s": sid, "d": hoy - timedelta(days=n), "mm": mm})
    # El 21,6 de hace 2 días: registro incompleto (12 h), como lo marca la importación.
    c.execute(sa.text("update external_observations set coverage_hours=12, quality_flag='PARCIAL' where station_id=:s and observation_date=:d"),
              {"s": sid, "d": hoy - timedelta(days=2)})

with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR")
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page()
    errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL + "/#mapa"); pg.wait_for_selector("text=Aportes · 7 días")
    pg.get_by_role("button", name="Red REM").click()
    pg.wait_for_selector("text=Red REM · 7 días")
    rows = pg.locator("table.rem tbody tr")
    rows.first.wait_for()
    assert rows.count() == 59, rows.count()
    assert pg.locator(".leaflet-marker-icon .mk.sq, .leaflet-marker-icon .mkdot").count() == 59
    assert pg.locator(".leaflet-marker-icon .mk.sq").count() >= 1
    top = rows.first.inner_text()
    assert top.startswith("Alto Pelado") and "29,0" in top and "2/7 d" in top and "General Pedernera" in top, top
    assert "*" in top, top                                        # incluye un día con registro incompleto
    assert "Universidad de La Punta" in pg.locator("body").inner_text()
    pg.screenshot(path=f"{SHOTS}/rem-1-mapa.png", full_page=False)
    pg.get_by_role("button", name="Por departamento").click()
    assert pg.locator("table.rem tbody tr").first.inner_text().split("\n")[0] == "La Botija"  # Ayacucho, A–Z
    pg.get_by_role("button", name="Hoy").click(); pg.wait_for_selector("text=Red REM · hoy")
    pg.get_by_role("button", name="Por lluvia").click()
    assert "7,4" in pg.locator("table.rem tbody tr").first.inner_text()
    pg.locator("table.rem tbody tr").first.get_by_role("button").click()
    pg.wait_for_selector("section[aria-label='Estación REM Alto Pelado']")
    pg.wait_for_selector(".ficha .spark i.p")
    assert "registro incompleto (1)" in pg.locator(".ficha").inner_text() and "720 m" in pg.locator(".ficha").inner_text()
    pg.screenshot(path=f"{SHOTS}/rem-2-ficha.png", full_page=False)
    pg.locator("table.rem").scroll_into_view_if_needed(); pg.wait_for_timeout(300)
    pg.screenshot(path=f"{SHOTS}/rem-3-tabla.png", full_page=False)

    # Admin: plan B, subir a mano el CSV del portal (formato oficial cp1252). Fechas de 2001 = datos DEMO.
    pg.goto(URL + "/#mapa"); pg.click("text=Ingresar o registrarme")
    pg.fill("input[autocomplete=name]", "Hernán DEMO"); email = f"{tag}-rem@ejemplo.com.ar"
    pg.fill("input[type=email]", email); pg.fill("input[type=password]", "clave-segura-9")
    pg.click("text=Crear cuenta y entrar"); pg.wait_for_selector("text=Agregar punto de medición")
    subprocess.run([sys.executable, "-m", "app.cli", "make-admin", email], cwd=BACKEND, check=True, env=os.environ)
    pg.reload(); pg.click("header >> text=Admin"); pg.wait_for_selector("text=Red oficial REM (ULP)")
    csv = '"Fecha";"Precipitación";"Temp Max";"Temp Min";"Temp Med"\r\n03/01/2001 00:00:00;4.50;30.00;12.00;20.00\r\n04/01/2001 00:00:00;;;;\r\n'  # formato real del portal
    pg.fill("input[inputmode=numeric]", "3")
    pg.set_input_files("input[type=file]", files=[{"name": "rem3.csv", "mimeType": "text/csv", "buffer": csv.encode("cp1252")}])
    pg.wait_for_function("() => { const e = [...document.querySelectorAll('[role=status]')].pop(); return e && e.textContent.includes('estaciones OK'); }")
    st = pg.locator("[role=status]").last.inner_text(); assert "1 días nuevos" in st, st
    pg.locator("text=Red oficial REM (ULP)").scroll_into_view_if_needed()
    pg.screenshot(path=f"{SHOTS}/rem-4-admin.png", full_page=False)
    assert not errors, errors
    b.close()
with eng.begin() as c:  # limpia el dato DEMO
    c.execute(sa.text("delete from external_observations where source_version like 'importación%' and observation_date < '2002-01-01'"))
print("OK e2e REM: 59 estaciones, tabla, orden, ficha y atribución")
