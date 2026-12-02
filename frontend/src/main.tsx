import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { registerSW } from "virtual:pwa-register";
import { api, cachedMe, isLogged, logout, Me, queue } from "./lib/api";
import Auth from "./pages/Auth";
import Gauges from "./pages/Gauges";
import History from "./pages/History";
import Home from "./pages/Home";
import NewGauge from "./pages/NewGauge";
import "./styles.css";

registerSW({ immediate: true });

type View = "cargar" | "historial" | "pluviometros" | "nuevo";
const NAV: { id: View; label: string; icon: string }[] = [
  { id: "cargar", label: "Cargar", icon: "M12 3c3 4 6 7.6 6 11a6 6 0 1 1-12 0c0-3.4 3-7 6-11z" },
  { id: "historial", label: "Historial", icon: "M4 5h16v15H4zM4 9h16M9 3v4M15 3v4" },
  { id: "pluviometros", label: "Pluviómetros", icon: "M12 21s-6-5.3-6-10a6 6 0 1 1 12 0c0 4.7-6 10-6 10zM12 13a2 2 0 1 0 0-4 2 2 0 0 0 0 4z" },
];

function App() {
  const [me, setMe] = useState<Me | null>(isLogged() ? cachedMe() : null);
  const [logged, setLogged] = useState(isLogged());
  const [view, setView] = useState<View>("cargar");
  const [back, setBack] = useState<View>("cargar");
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

  useEffect(() => { window.scrollTo(0, 0); }, [view]);

  function doLogout() {
    if (pendingCount > 0 && !askLogout) { setAskLogout(true); return; }
    logout(); setLogged(false); setMe(null); setAskLogout(false);
  }
  const newGauge = (from: View) => { setBack(from); setView("nuevo"); };

  if (!logged) return <Auth onDone={() => setLogged(true)} />;
  if (!me) return <main className="wrap"><p className="mut">Cargando…</p></main>;
  return (
    <>
      <header className="top"><b>Pluviómetro Provincial de San Luis</b>
        <button className="link" onClick={doLogout}>{askLogout ? "Salir igual" : "Salir"}</button></header>
      {!online && <div className="offline" role="status">Sin conexión · podés seguir cargando, se guarda en el celular</div>}
      {askLogout && <p className="warn wrap">Tenés {pendingCount} lectura(s) sin sincronizar. Si salís, quedan en el celular y se envían cuando vuelvas a entrar con esta cuenta.</p>}
      <div className="page">
        {view === "cargar" && <Home me={me} online={online} onNewGauge={() => newGauge("cargar")} onHistory={() => setView("historial")} />}
        {view === "historial" && <History />}
        {view === "pluviometros" && <Gauges online={online} onNew={() => newGauge("pluviometros")} />}
        {view === "nuevo" && <NewGauge onDone={() => setView(back)} onCancel={() => setView(back)} />}
      </div>
      <nav className="bnav" aria-label="Secciones">
        {NAV.map((n) => (
          <button key={n.id} className={view === n.id ? "on" : ""} aria-current={view === n.id ? "page" : undefined} onClick={() => setView(n.id)}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={n.icon} /></svg>
            <span>{n.label}{n.id === "cargar" && pendingCount > 0 ? ` (${pendingCount})` : ""}</span>
          </button>))}
      </nav>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
