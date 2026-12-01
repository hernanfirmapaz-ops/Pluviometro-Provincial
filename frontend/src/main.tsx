import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { isLogged, logout } from "./lib/api";
import Auth from "./pages/Auth";
import Home from "./pages/Home";
import NewGauge from "./pages/NewGauge";
import "./styles.css";

function App() {
  const [logged, setLogged] = useState(isLogged());
  const [view, setView] = useState<"home" | "gauge">("home");
  if (!logged) return <Auth onDone={() => setLogged(true)} />;
  return (
    <>
      <header className="top"><b>Pluviómetro Provincial de San Luis</b>
        <button className="link" onClick={() => { logout(); setLogged(false); }}>Salir</button></header>
      {view === "home" ? <Home onNewGauge={() => setView("gauge")} />
        : <NewGauge onDone={() => setView("home")} onCancel={() => setView("home")} />}
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
