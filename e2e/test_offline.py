"""Prueba de punta a punta del modo sin señal (SDD §13, criterio de aceptación #11).

Requiere: API en :8000 (Postgres) y `npm run build && npx vite preview --port 4173` en frontend/.
Uso: python e2e/test_offline.py   (datos de prueba marcados DEMO)
"""
import os, sys, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
CHROME = os.environ.get("CHROME")  # opcional: ruta a Chrome del sistema
SHOTS = os.environ.get("SHOTS", "/tmp/shots")
os.makedirs(SHOTS, exist_ok=True)
_hoy = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()  # misma fecha que usa la app
d = lambda n: (_hoy - timedelta(days=n)).isoformat()

with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    email = f"offline-{uuid.uuid4().hex[:8]}@ejemplo.com.ar"

    # 1) En línea: cuenta, pluviómetro, una lectura para generar conflicto después.
    pg.goto(URL + "/#cuenta")
    pg.fill("input[autocomplete=name]", "Prueba Offline DEMO"); pg.fill("input[type=email]", email)
    pg.fill("input[type=password]", "clave-segura-9"); pg.click("text=Crear cuenta y entrar")
    pg.click("text=Agregar punto de medición")
    pg.fill("input[placeholder='Ej.: La Aguada']", "Campo DEMO"); pg.fill("input[placeholder='Ej.: Casco, Lote 12']", "Casco")
    pg.locator(".map").click(position={"x": 150, "y": 150}); pg.click("button:has-text('Guardar')")
    pg.wait_for_selector("text=Registrar lluvia")
    pg.fill("input[type=date]", d(3)); pg.fill("input.mm", "10"); pg.click("button:has-text('Guardar')")
    pg.wait_for_selector("text=Guardado:")
    pg.evaluate("navigator.serviceWorker.ready")
    pg.reload(); pg.wait_for_selector("text=Registrar lluvia")
    assert pg.evaluate("!!navigator.serviceWorker.controller"), "el service worker no controla la página"

    # 2) Sin señal: la app abre igual (desde el celular) y guarda lecturas localmente.
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_selector("text=Sin conexión · podés seguir cargando")
    for day, mm in [(d(1), "7,5"), (d(2), "0"), (d(3), "25")]:  # la última choca con la del día d(3)
        pg.fill("input[type=date]", day); pg.fill("input.mm", mm); pg.click("button:has-text('Guardar')")
        pg.wait_for_selector("text=quedó guardado en este celular")
    pg.wait_for_selector("text=3 sin sincronizar")
    body = pg.locator("body").inner_text()
    assert "NaN" not in body and "7,5 mm" in body, body
    assert "10,0" in pg.locator("table.hist").inner_text(), "sin señal debe mostrar el último historial visto"
    pg.screenshot(path=f"{SHOTS}/offline_1_pendientes.png", full_page=True)

    # 3) Se cierra la app y se vuelve a abrir sin señal: las pendientes siguen ahí.
    pg.close(); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector("text=3 sin sincronizar")

    # 4) Vuelve la señal: se envían solas, sin duplicar; el conflicto queda a la vista.
    ctx.set_offline(False)
    pg.wait_for_selector("text=1 sin sincronizar", timeout=15000)
    pg.wait_for_selector("text=Conflicto: ya hay dato ese día")
    pg.wait_for_timeout(800)
    pg.screenshot(path=f"{SHOTS}/offline_2_sincronizado.png", full_page=True)
    hist = pg.locator("table.hist").inner_text()
    assert "7,5" in hist and "0 mm registrados" in hist, hist
    # Reintento forzado: no debe crear duplicados (idempotencia).
    pg.click("text=Reintentar ahora"); pg.wait_for_timeout(800)
    rows = pg.evaluate("""async () => {
        const h = {Authorization: 'Bearer ' + localStorage.getItem('pl_a')};
        const g = (await (await fetch('/api/v1/gauges', {headers: h})).json())[0];
        const t = new Date().toISOString().slice(0,10);
        return (await (await fetch(`/api/v1/gauges/${g.id}/observations?from=${new Date(Date.now()-90*864e5).toISOString().slice(0,10)}&to=${t}`, {headers: h})).json())
          .map(o => [o.observation_date, o.rainfall_mm]);
    }""")
    assert sorted(rows) == sorted([[d(3), "10.00"], [d(2), "0.00"], [d(1), "7.50"]]), rows
    pg.click("text=Descartar"); pg.wait_for_selector("text=sin sincronizar", state="detached")
    assert not errors, errors
    print("OK offline:", rows)
    b.close()
