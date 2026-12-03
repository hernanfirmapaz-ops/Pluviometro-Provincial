"""E2E: las lecturas cargadas sin señal se envían con la app CERRADA cuando vuelve la señal (Background Sync).

Requiere API en :8000 y `npx vite preview --port 4173`. Datos de prueba marcados DEMO.
Chrome dispara el evento "sync" al recuperar conexión. Si el navegador de prueba no lo dispara solo,
se dispara por el protocolo de depuración (lo mismo que hace Chrome al volver la señal).
"""
import os, time, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import httpx
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
API = URL + "/api/v1"
CHROME = os.environ.get("CHROME")
hoy = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()
d = lambda n: (hoy - timedelta(days=n)).isoformat()

with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL + "/#cuenta")
    pg.fill("input[autocomplete=name]", "Segundo plano DEMO"); pg.fill("input[type=email]", f"bg-{uuid.uuid4().hex[:8]}@ejemplo.com.ar")
    pg.fill("input[type=password]", "clave-segura-9"); pg.click("text=Crear cuenta y entrar")
    pg.click("text=Agregar punto de medición")
    pg.fill("input[placeholder='Ej.: La Aguada']", "Campo DEMO"); pg.fill("input[placeholder='Ej.: Casco, Lote 12']", "Casco")
    pg.locator(".map").click(position={"x": 150, "y": 150}); pg.click("button:has-text('Guardar')")
    pg.wait_for_selector("text=Registrar lluvia")
    pg.evaluate("navigator.serviceWorker.ready"); pg.reload(); pg.wait_for_selector("text=Registrar lluvia")
    assert pg.evaluate("!!navigator.serviceWorker.controller")
    token = pg.evaluate("localStorage.getItem('pl_a')")
    h = {"Authorization": "Bearer " + token}
    gid = httpx.get(API + "/gauges", headers=h).json()[0]["id"]

    # Sin señal: dos lecturas quedan en el celular.
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_selector("text=Sin conexión · podés seguir cargando")
    for day, mm in [(d(1), "6"), (d(2), "0")]:
        pg.fill("input[type=date]", day); pg.fill("input.mm", mm); pg.click("button:has-text('Guardar')")
        pg.wait_for_selector("text=aunque cierres la app")
    pg.wait_for_selector("text=2 sin sincronizar")
    assert pg.evaluate("(async () => !!(await navigator.serviceWorker.ready).sync)()"), "el navegador no soporta Background Sync"

    # Se "cierra" la app (no queda ninguna pantalla de la app abierta) y vuelve la señal.
    cdp = ctx.new_cdp_session(pg)
    cdp.send("ServiceWorker.enable")
    regs = []
    cdp.on("ServiceWorker.workerRegistrationUpdated", lambda e: regs.extend(e["registrations"]))
    pg.goto("about:blank")
    ctx.set_offline(False)

    url = f"{API}/gauges/{gid}/observations?from={d(5)}&to={d(0)}"
    rows, how = [], "natural"
    for i in range(30):
        rows = httpx.get(url, headers=h).json()
        if len(rows) == 2: break
        if i == 8:  # el navegador de prueba no disparó "sync" solo: se dispara como lo haría Chrome
            how = "disparado por CDP"
            reg = next(r for r in regs if r["scopeURL"].startswith(URL))
            cdp.send("ServiceWorker.dispatchSyncEvent", {"origin": URL, "registrationId": reg["registrationId"],
                                                        "tag": "pl-sync", "lastChance": False})
        time.sleep(1)
    got = sorted((r["observation_date"], r["rainfall_mm"]) for r in rows)
    assert got == [(d(2), "0.00"), (d(1), "6.00")], got
    assert len(rows) == 2, "sin duplicados"

    # Al abrir la app, ya no hay pendientes.
    pg.goto(URL); pg.wait_for_selector("text=Registrar lluvia")
    pg.wait_for_timeout(1500)
    assert "sin sincronizar" not in pg.locator("body").inner_text()
    assert not errors, errors
    print(f"OK segundo plano ({how}):", got)
    b.close()
