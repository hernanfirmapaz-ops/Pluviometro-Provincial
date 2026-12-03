"""E2E: indicador de carga sobre el mapa (D53). Se demoran a propósito las respuestas de la API.

Requiere API en :8000 y `npx vite preview --port 4173`.
"""
import os
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR")
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))

    # Servidor "dormido": mientras window.__lento sea true, cada pedido a la API pública tarda 8 s
    pg.add_init_script("""window.__lento = true; const f0 = window.fetch;
      window.fetch = (u, o) => (String(u).includes('/public/') && window.__lento
        ? new Promise((r) => setTimeout(r, 8000)).then(() => f0(u, o)) : f0(u, o));""")
    pg.goto(URL + "/#mapa")
    pg.wait_for_selector(".map-loading >> text=Cargando datos…", timeout=4000)
    assert pg.locator(".topbusy").count() == 1
    pg.screenshot(path=f"{SHOTS}/carga-1-mapa.png")
    pg.wait_for_timeout(7000)                                                     # demora larga: el texto no cambia
    assert pg.inner_text(".map-loading").strip() == "Cargando datos…"
    pg.wait_for_selector(".map-loading", state="detached", timeout=30000)        # al terminar desaparece
    assert pg.locator(".topbusy").count() == 0
    pg.evaluate("window.__lento = false")
    # Respuesta rápida: no debe parpadear el aviso
    pg.click("text=Red REM"); pg.wait_for_timeout(1500)
    assert pg.locator(".map-loading").count() == 0
    assert not errors, errors
    print("OK indicador de carga en el mapa (siempre \"Cargando datos…\", sin parpadeo)")
    b.close()
