"""E2E: portada, tutorial, carga sin cuenta y pase de esas lecturas a la cuenta nueva (D48).

Requiere API en :8000 y `npx vite preview --port 4173`. Datos de prueba marcados DEMO.
"""
import os, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
today = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()
ago = lambda n: (today - timedelta(days=n)).isoformat()

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR",
                        geolocation={"latitude": -33.70, "longitude": -65.47}, permissions=["geolocation"])
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))

    # 1) Primera visita: portada + tutorial automático de 5 pasos
    pg.goto(URL); pg.wait_for_selector("text=¿Cuánto llovió")
    pg.wait_for_selector("role=dialog >> text=Bienvenido")
    pg.screenshot(path=f"{SHOTS}/bienvenida-1-tutorial.png")
    for _ in range(4): pg.click("role=dialog >> text=Siguiente")
    pg.wait_for_selector("text=Tu historial, con cuenta"); pg.click("text=¡Listo!")
    assert pg.locator("role=dialog").count() == 0
    pg.screenshot(path=f"{SHOTS}/bienvenida-2-portada.png", full_page=True)
    pg.reload(); pg.wait_for_selector("text=¿Cuánto llovió"); pg.wait_for_timeout(300)
    assert pg.locator("role=dialog").count() == 0, "el tutorial solo se abre solo la primera vez"
    pg.click("header >> button.help"); pg.wait_for_selector("role=dialog >> text=Bienvenido"); pg.click("text=Saltar")

    # 2) Sin cuenta: lata, 12,5 mm hoy; balde ayer (600 ml en boca de 10 cm = 76,4 mm); quedan en el celular
    pg.click("text=Cargar lluvia ahora"); pg.wait_for_selector("text=Modo sin cuenta")
    pg.click("text=Usar mi ubicación"); pg.click("text=Listo"); pg.wait_for_selector("text=Ubicación marcada (-33.700, -65.470)")
    pg.select_option("select", "CAN")
    pg.fill("input.mm", "12,5"); pg.click("form button:has-text('Guardar')")
    pg.wait_for_selector("text=Guardado en este celular: 12,5 mm")
    pg.select_option("select", "CONTAINER"); pg.fill("input[type=date]", ago(1))
    pg.fill("input[placeholder='30']", "10"); pg.fill("input[placeholder='0']", "600")
    pg.wait_for_selector("text== 76,4 mm"); pg.click("form button:has-text('Guardar')")
    pg.wait_for_selector("text=En este celular (2)")
    pg.screenshot(path=f"{SHOTS}/bienvenida-3-invitado.png", full_page=True)
    pg.reload(); pg.wait_for_selector("text=En este celular (2)")   # vuelve directo al modo sin cuenta

    # 3) Crear cuenta → pasar las 2 lecturas a un punto nuevo
    pg.click("text=Crear cuenta y guardar"); pg.wait_for_selector("text=pasan a tu historial")
    pg.fill("input[autocomplete=name]", "Invitado DEMO"); pg.fill("input[type=email]", f"inv-{uuid.uuid4().hex[:8]}@ejemplo.com.ar")
    pg.fill("input[type=password]", "clave-segura-9"); pg.click("text=Crear cuenta y entrar")
    pg.wait_for_selector("text=Guardar tus 2 lecturas")
    pg.fill("input[placeholder='Ej.: Casco']", "Casco DEMO")
    pg.wait_for_selector("text=Revisá la ubicación")
    pg.screenshot(path=f"{SHOTS}/bienvenida-4-pasar.png", full_page=True)
    pg.click("text=Guardar en mi cuenta"); pg.wait_for_selector("nav.bnav")
    assert pg.evaluate("localStorage.getItem('pl_guest')") is None
    pg.click("nav.bnav >> text=Historial"); pg.click("text=Tabla"); pg.wait_for_selector("table.hist >> text=76,4")
    t = pg.inner_text("table.hist")
    assert "12,5" in t and "76,4" in t, t
    assert not errors, errors
    print("OK bienvenida + invitado + pase a cuenta")
    b.close()
