import { useEffect, useState } from "react";
import { busy } from "../lib/api";

/** Estado de carga global (D53): aparece tras 250 ms para no parpadear en respuestas rápidas. */
export function useBusy() {
  const [n, setN] = useState(busy.get());
  const [on, setOn] = useState(false);
  useEffect(() => busy.subscribe(setN), []);
  useEffect(() => {
    if (n === 0) { setOn(false); return; }
    const a = setTimeout(() => setOn(true), 250);
    return () => clearTimeout(a);
  }, [n > 0]);
  return on;
}

/** Ruedita con texto, para reemplazar "Cargando…". */
export function Spinner({ text = "Cargando datos…" }: { text?: string }) {
  return <p className="loading" role="status" aria-live="polite"><span className="spin" aria-hidden="true" />{text}</p>;
}

/** Sobre el mapa: ruedita centrada mientras se traen datos. */
export function MapLoading() {
  if (!useBusy()) return null;
  return <div className="map-loading" role="status" aria-live="polite"><span className="spin" aria-hidden="true" /><span>Cargando datos…</span></div>;
}

/** Barra fina arriba de todo, en cualquier pantalla. */
export function TopBusyBar() {
  return useBusy() ? <div className="topbusy" aria-hidden="true" /> : null;
}
