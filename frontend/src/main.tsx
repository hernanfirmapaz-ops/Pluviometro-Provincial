import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { registerSW } from "virtual:pwa-register";
import { api, cachedMe, isLogged, logout, Me, queue, requestBackgroundSync, shareSessionWithSW } from "./lib/api";
import Admin from "./pages/Admin";
import Auth from "./pages/Auth";
import Gauges from "./pages/Gauges";
import History from "./pages/History";
import Home from "./pages/Home";
import MapPage from "./pages/MapPage";
import NewGauge from "./pages/NewGauge";
import Welcome from "./pages/Welcome";
import ResetPassword from "./pages/ResetPassword";
import GuestHome from "./pages/GuestHome";
import GuestImport from "./pages/GuestImport";
import Tour from "./components/Tour";
import { Spinner, TopBusyBar } from "./components/Loading";
import { guest, tourSeen } from "./lib/guest";
import { InstallHint } from "./components/Share";
import "./styles.css";

// Busca versión nueva al volver a la app y cada hora (la app instalada puede quedar abierta días).
registerSW({ immediate: true, onRegisteredSW(_url, r) {
  if (!r) return;
  const check = () => { if (navigator.onLine) r.update().catch(() => {}); };
  setInterval(check, 60 * 60 * 1000);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") check(); });
} });

type View = "cargar" | "historial" | "mapa" | "pluviometros" | "nuevo" | "admin";
const NAV: { id: View; label: string; icon: string }[] = [
  { id: "cargar", label: "Cargar", icon: "M12 3c3 4 6 7.6 6 11a6 6 0 1 1-12 0c0-3.4 3-7 6-11z" },
  { id: "historial", label: "Historial", icon: "M4 5h16v15H4zM4 9h16M9 3v4M15 3v4" },
  { id: "mapa", label: "Mapa", icon: "M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14" },
  { id: "pluviometros", label: "Pluviómetros", icon: "M12 21s-6-5.3-6-10a6 6 0 1 1 12 0c0 4.7-6 10-6 10zM12 13a2 2 0 1 0 0-4 2 2 0 0 0 0 4z" },
];
// #mapa abre directo el mapa público (link para compartir).
const startPublicMap = () => location.hash === "#mapa";

function App() {
  const [me, setMe] = useState<Me | null>(isLogged() ? cachedMe() : null);
  const [logged, setLogged] = useState(isLogged());
  const [view, setView] = useState<View>(startPublicMap() ? "mapa" : "cargar");
  const [publicMap, setPublicMap] = useState(startPublicMap());
  const [back, setBack] = useState<View>("cargar");
  const [online, setOnline] = useState(navigator.onLine);
  const [pendingCount, setPendingCount] = useState(0);
  const [askLogout, setAskLogout] = useState(false);
  // Sin cuenta: portada → cargar sin cuenta / mapa / cuenta (D48)
  const [anon, setAnon] = useState<"inicio" | "invitado" | "cuenta">(location.hash === "#cuenta" ? "cuenta" : guest.count() ? "invitado" : "inicio");
  const [authMode, setAuthMode] = useState<"reg" | "in">("reg");
  const [tour, setTour] = useState(!tourSeen.get() && !startPublicMap());
  const [importGuest, setImportGuest] = useState(false);
  const help = <button className="link help" aria-label="Cómo funciona" onClick={() => setTour(true)}>?</button>;

  useEffect(() => { if (logged) api.me().then(setMe).catch(() => { if (!cachedMe()) { logout(); setLogged(false); } }); }, [logged]);

  // Sincronización: al iniciar, al volver la señal y cada 30 s mientras haya pendientes.
  useEffect(() => {
    if (!me) return;
    shareSessionWithSW();
    const count = () => queue.list(me.id).then((l) => { setPendingCount(l.length); if (l.some((p) => p.status === "PENDING")) requestBackgroundSync(); });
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
    logout(); setLogged(false); setMe(null); setAskLogout(false); setView("cargar"); setAnon("inicio");
  }
  const newGauge = (from: View) => { setBack(from); setView("nuevo"); };

  // Enlace de clave nueva (#clave=…), venga del correo o del administrador por WhatsApp (D50)
  const [resetTok, setResetTok] = useState(() => (location.hash.startsWith("#clave=") ? location.hash.slice(7) : ""));
  if (resetTok) return <ResetPassword token={resetTok}
    onCancel={() => { history.replaceState(null, "", " "); setResetTok(""); }}
    onDone={() => { history.replaceState(null, "", " "); setResetTok(""); api.me().then(setMe).catch(() => {}); setLogged(true); setView("cargar"); setImportGuest(guest.count() > 0); }} />;
  const toAuth = (m: "reg" | "in") => { setAuthMode(m); setAnon("cuenta"); setPublicMap(false); history.replaceState(null, "", " "); };
  const home = () => { setAnon("inicio"); setPublicMap(false); history.replaceState(null, "", " "); };
  if (!logged) {
    const top = (extra?: JSX.Element) => (
      <header className="top"><button className="link brand" onClick={home}>💧 Pluviómetro San Luis</button><span className="row">{extra}{help}</span></header>);
    let body: JSX.Element;
    if (publicMap) body = <>{top(<>{anon === "invitado" && <button className="link" onClick={() => { setPublicMap(false); history.replaceState(null, "", " "); }}>Cargar</button>}<button className="link" onClick={() => toAuth("reg")}>Ingresar o registrarme</button></>)}<MapPage /></>;
    else if (anon === "invitado") body = <>{top(<><button className="link" onClick={() => { setPublicMap(true); history.replaceState(null, "", "#mapa"); }}>Mapa</button><button className="link" onClick={() => toAuth("in")}>Ingresar</button></>)}<GuestHome onRegister={() => toAuth("reg")} /></>;
    else if (anon === "cuenta") body = <Auth initial={authMode} onBack={home}
      onDone={() => { history.replaceState(null, "", " "); setLogged(true); setPublicMap(false); setView("cargar"); setImportGuest(guest.count() > 0); }}
      onMap={() => { setPublicMap(true); history.replaceState(null, "", "#mapa"); }} />;
    else body = <>{top()}<Welcome onGuest={() => setAnon("invitado")} onAuth={toAuth} onTour={() => setTour(true)}
      onMap={() => { setPublicMap(true); history.replaceState(null, "", "#mapa"); }} /></>;
    return <><TopBusyBar />{body}<Tour open={tour} onClose={() => setTour(false)} /></>;
  }
  if (!me) return <main className="wrap"><Spinner /></main>;
  if (importGuest) return <GuestImport shareDefault={!!me.share_consent_at} onDone={() => setImportGuest(false)} />;
  return (
    <>
      <header className="top"><b className="brand">💧 Pluviómetro San Luis</b>
        <span className="row">{me.is_admin && <button className="link" onClick={() => setView("admin")}>Admin</button>}
          {help}<button className="link" onClick={doLogout}>{askLogout ? "Salir igual" : "Salir"}</button></span></header>
      {!online && <div className="offline" role="status">Sin conexión · podés seguir cargando, se guarda en el celular</div>}
      {askLogout && <p className="warn wrap">Tenés {pendingCount} lectura(s) sin sincronizar. Si salís, quedan en el celular y se envían cuando vuelvas a entrar con esta cuenta.</p>}
      <div className="page">
        {view === "cargar" && <div className="wrap" style={{ paddingBottom: 0 }}><InstallHint /></div>}
        {view === "cargar" && <Home me={me} online={online} onNewGauge={() => newGauge("cargar")} onHistory={() => setView("historial")} />}
        {view === "historial" && <History />}
        {view === "mapa" && <MapPage />}
        {view === "pluviometros" && <Gauges online={online} onNew={() => newGauge("pluviometros")} />}
        {view === "nuevo" && <NewGauge shareDefault={!!me.share_consent_at} onDone={() => setView(back)} onCancel={() => setView(back)} />}
        {view === "admin" && me.is_admin && <Admin />}
      </div>
      <nav className="bnav" aria-label="Secciones">
        {NAV.map((n) => (
          <button key={n.id} className={view === n.id ? "on" : ""} aria-current={view === n.id ? "page" : undefined} onClick={() => setView(n.id)}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={n.icon} /></svg>
            <span>{n.label}{n.id === "cargar" && pendingCount > 0 ? ` (${pendingCount})` : ""}</span>
          </button>))}
      </nav>
      <TopBusyBar /><Tour open={tour} onClose={() => setTour(false)} />
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
