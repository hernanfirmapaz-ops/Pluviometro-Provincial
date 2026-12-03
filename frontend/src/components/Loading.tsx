import { useEffect, useState } from "react";
import { busy } from "../lib/api";

/** Estado de carga global (D53): `on` aparece tras 250 ms (evita parpadeos); `slow` tras 6 s seguidos, típico de
 *  cuando el servidor gratuito estaba dormido y tarda hasta un minuto en despertar. */
export function useBusy() {
  const [n, setN] = useState(busy.get());
  const [on, setOn] = useState(false);
  const [slow, setSlow] = useState(false);
  useEffect(() => busy.subscribe(setN), []);
  useEffect(() => {
    if (n === 0) { setOn(false); setSlow(false); return; }
    const a = setTimeout(() => setOn(true), 250), b = setTimeout(() => setSlow(true), 6000);
    return () => { clearTimeout(a); clearTimeout(b); };
  }, [n > 0]);
  return { on, slow };
}

export const SLOW_MSG = "Despertando el servidor (es gratuito y se duerme si nadie lo usa): puede tardar hasta un minuto.";

/** Ruedita con texto, para reemplazar "Cargando…". */
export function Spinner({ text = "Cargando datos…" }: { text?: string }) {
  const { slow } = useBusy();
  return (
    <p className="loading" role="status" aria-live="polite">
      <span className="spin" aria-hidden="true" />{text}{slow && <span className="mut"> {SLOW_MSG}</span>}
    </p>);
}

/** Sobre el mapa: ruedita centrada mientras se traen datos. */
export function MapLoading() {
  const { on, slow } = useBusy();
  if (!on) return null;
  return (
    <div className="map-loading" role="status" aria-live="polite">
      <span className="spin" aria-hidden="true" />
      <span>{slow ? SLOW_MSG : "Cargando datos…"}</span>
    </div>);
}

/** Barra fina arriba de todo, en cualquier pantalla. */
export function TopBusyBar() {
  const { on } = useBusy();
  return on ? <div className="topbusy" aria-hidden="true" /> : null;
}
