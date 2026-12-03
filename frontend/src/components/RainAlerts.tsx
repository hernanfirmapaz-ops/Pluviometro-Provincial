import { useEffect, useState } from "react";
import { api } from "../lib/api";

const supported = () => typeof window !== "undefined" && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
const b64 = (s: string) => { const p = "=".repeat((4 - (s.length % 4)) % 4); const r = atob((s + p).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(r, (c) => c.charCodeAt(0)); };

/** Cartel "llovió cerca" + activar/desactivar avisos en el celular (D57). */
export default function RainAlerts({ onPick }: { onPick: (gaugeId: string) => void }) {
  const [near, setNear] = useState<Awaited<ReturnType<typeof api.nearbyRain>>>([]);
  const [state, setState] = useState<"na" | "off" | "on" | "denied">("na");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    api.nearbyRain().then(setNear).catch(() => setNear([]));
    if (!supported()) return;
    if (Notification.permission === "denied") { setState("denied"); return; }
    navigator.serviceWorker.ready.then((r) => r.pushManager.getSubscription()).then((s) => setState(s ? "on" : "off")).catch(() => setState("off"));
  }, []);

  async function enable() {
    setMsg("");
    try {
      if ((await Notification.requestPermission()) !== "granted") { setState("denied"); return; }
      const reg = await navigator.serviceWorker.ready;
      const { public_key } = await api.pushKey();
      const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(public_key) });
      await api.pushSubscribe(sub.toJSON());
      setState("on"); setMsg("Listo: te avisamos cuando llueva cerca y no hayas cargado.");
    } catch { setMsg("No se pudieron activar los avisos en este celular."); }
  }
  async function disable() {
    try {
      const s = await (await navigator.serviceWorker.ready).pushManager.getSubscription();
      if (s) { await api.pushUnsubscribe(s.endpoint).catch(() => {}); await s.unsubscribe(); }
      setState("off"); setMsg("Avisos desactivados.");
    } catch { setMsg("No se pudo desactivar."); }
  }

  return <>
    {near.map((n) => (
      <div key={n.gauge_id} className="nearby" role="status">
        <span>🌧️ <b>Llovió cerca de {n.gauge_name}:</b> {Number(n.mm).toLocaleString("es-AR")} mm en {n.source}. ¿Cuánto llovió en tu campo?</span>
        <button className="sec" onClick={() => onPick(n.gauge_id)}>Cargar</button>
      </div>))}
    {state === "off" && <div className="alerton"><span>🔔 ¿Querés que te avisemos cuando llueva cerca de tu campo?</span>
      <button className="sec" onClick={enable}>Activar avisos</button></div>}
    {state === "on" && <p className="mut">🔔 Avisos de lluvia cercana activados · <button className="link" onClick={disable}>Desactivar</button></p>}
    {state === "denied" && <p className="mut">🔕 Los avisos están bloqueados en este navegador. Se activan desde la configuración del sitio.</p>}
    {msg && <p className="ok" role="status">{msg}</p>}
  </>;
}
