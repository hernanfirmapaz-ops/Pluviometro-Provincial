import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { registerSW } from "virtual:pwa-register";
import { api, cachedMe, isLogged, logout, Me, queue } from "./lib/api";
import Auth from "./pages/Auth";
import Home from "./pages/Home";
import NewGauge from "./pages/NewGauge";
import "./styles.css";

registerSW({ immediate: true });

function App() {
  const [me, setMe] = useState<Me | null>(isLogged() ? cachedMe() : null);
  const [logged, setLogged] = useState(isLogged());
  const [view, setView] = useState<"home" | "gauge">("home");
  const [online, setOnline] = useState(navigator.onLine);
  const [pendingCount, setPendingCount] = useState(0);
  const [askLogout, setAskLogout] = useState(false);

  useEffect(() => { if (logged) api.me().then(setMe).catch(() => { if (!cachedMe()) { logout(); setLogged(false); } }); }, [logged]);

  // Sincronización: al iniciar, al volver la señal y cada 30 s mientras haya pendientes.
  useEffect(() => {
    if (!me) return;
    const count = () => queue.list(me.id).then((l) => setPendingCount(l.length));
    const goOnline = () => { setOnline(true); queue.sync(me.id, true); };
    const goOffline = () => setOnline(false);
    window.addEventListener("online", goOnline); window.addEventListener("offline", goOffline);
    const unsub = queue.subscribe(count);
    count(); if (navigator.onLine) queue.sync(me.id, true);
    const t = setInterval(() => { if (navigator.onLine) queue.sync(me.id); }, 30_000);
    return () => { window.removeEventListener("online", goOnline); window.removeEventListener("offline", goOffline); unsub(); clearInterval(t); };
  }, [me?.id]);

  function doLogout() {
    if (pendingCount > 0 && !askLogout) { setAskLogout(true); return; }
    logout(); setLogged(false); setMe(null); setAskLogout(false);
  }

  if (!logged) return <Auth onDone={() => setLogged(true)} />;
  if (!me) return <main className="wrap"><p className="mut">Cargando…</p></main>;
  return (
    <>
      <header className="top"><b>Pluviómetro Provincial de San Luis</b>
        <button className="link" onClick={doLogout}>{askLogout ? "Salir igual" : "Salir"}</button></header>
      {!online && <div className="offline" role="status">Sin conexión · podés seguir cargando, se guarda en el celular</div>}
      {askLogout && <p className="warn wrap">Tenés {pendingCount} lectura(s) sin sincronizar. Si salís, quedan en el celular y se envían cuando vuelvas a entrar con esta cuenta.</p>}
      {view === "home" ? <Home me={me} online={online} onNewGauge={() => setView("gauge")} />
        : <NewGauge onDone={() => setView("home")} onCancel={() => setView("home")} />}
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
