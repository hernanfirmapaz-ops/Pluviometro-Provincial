import { useEffect, useState } from "react";

const APP = "Pluviómetro Provincial de San Luis";
export const siteUrl = () => location.origin + "/";

export const MESSAGES = {
  invitar: (url: string) =>
    `🌧️ ¿Cuánto llovió en tu campo? Anotalo en el *${APP}*.\n\n` +
    `✅ Gratis, desde el celular y sin señal\n✅ Sirve pluviómetro, lata o balde (o avisar solo si llovió)\n` +
    `✅ Se compara con la estación más cercana de la REM (Red de Estaciones Meteorológicas)\n✅ Podés probar sin registrarte\n\n` +
    `Tu dato suma al mapa de lluvias de la provincia (ubicación aproximada, nunca tu nombre).\n\n👉 ${url}`,
  mapa: (url: string) =>
    `Mirá cuánto llovió en San Luis: productores y las 59 estaciones oficiales de la REM en un solo mapa.\n\n👉 ${url}#mapa`,
};

/** Botones para compartir por WhatsApp (wa.me funciona en celular y PC), menú del sistema o copiar el link. */
export function ShareButtons({ kind, compact = false }: { kind: keyof typeof MESSAGES; compact?: boolean }) {
  const [msg, setMsg] = useState("");
  const url = siteUrl();
  const text = MESSAGES[kind](url);
  const link = kind === "mapa" ? url + "#mapa" : url;
  const canShare = typeof navigator !== "undefined" && !!navigator.share;

  async function copy() {
    try { await navigator.clipboard.writeText(link); setMsg("Link copiado."); }
    catch { setMsg(link); }
  }
  async function share() {
    try { await navigator.share({ title: APP, text, url: link }); } catch { /* cancelado */ }
  }

  return (
    <div className={"share" + (compact ? " compact" : "")}>
      <a className="btn wa" href={`https://wa.me/?text=${encodeURIComponent(text)}`} target="_blank" rel="noopener">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 0 0-7.8 13.5L3 21l4.6-1.2A9 9 0 1 0 12 3zm4.7 12.6c-.2.6-1.2 1.1-1.7 1.2-.4 0-1 .2-3.2-.7-2.7-1.1-4.4-3.9-4.5-4.1-.1-.2-1.1-1.4-1.1-2.7s.7-1.9.9-2.2c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.3.5-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.6 2.1 1.1 1 2 1.3 2.3 1.4.3.1.5.1.6-.1l.8-1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.3z"/></svg>
        {kind === "mapa" ? "Compartir mapa por WhatsApp" : "Invitar por WhatsApp"}
      </a>
      {!compact && <div className="row">
        {canShare && <button type="button" className="sec" onClick={share}>Otras apps…</button>}
        <button type="button" className="sec" onClick={copy}>Copiar link</button>
        {msg && <span className="mut" role="status">{msg}</span>}
      </div>}
    </div>
  );
}

type BIPEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };
let deferred: BIPEvent | null = null;
if (typeof window !== "undefined") {
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferred = e as BIPEvent; window.dispatchEvent(new Event("pl-installable")); });
}

const isStandalone = () => matchMedia("(display-mode: standalone)").matches || (navigator as any).standalone === true;
const ua = () => navigator.userAgent;
const inWhatsApp = () => /WhatsApp/i.test(ua()) || (/Android/.test(ua()) && /; wv\)/.test(ua()));
const isIOS = () => /iPhone|iPad|iPod/.test(ua());

/** Aviso para instalar la app en la pantalla de inicio. Se adapta a: navegador de WhatsApp, Android y iPhone. */
export function InstallHint() {
  const [can, setCan] = useState(!!deferred);
  const [hidden, setHidden] = useState(() => { try { return isStandalone() || localStorage.getItem("pl_install_hide") === "1"; } catch { return isStandalone(); } });
  useEffect(() => { const f = () => setCan(true); window.addEventListener("pl-installable", f); return () => window.removeEventListener("pl-installable", f); }, []);
  if (hidden) return null;
  const hide = () => { setHidden(true); try { localStorage.setItem("pl_install_hide", "1"); } catch {} };

  let body: JSX.Element;
  if (can) body = <><span>Instalá la app en tu celular: abre más rápido y funciona sin señal.</span>
    <button onClick={async () => { await deferred?.prompt(); const r = await deferred?.userChoice; if (r?.outcome === "accepted") hide(); }}>Instalar app</button></>;
  else if (inWhatsApp()) body = <span>Para instalar la app, abrila en tu navegador: tocá <b>⋮</b> arriba a la derecha y elegí <b>Abrir en Chrome</b> (o <b>Abrir en el navegador</b>).</span>;
  else if (isIOS()) body = <span>Para instalarla: tocá <b>Compartir</b> <span aria-hidden>⬆︎</span> y después <b>Agregar a inicio</b>.</span>;
  else body = <span>Para instalarla: menú <b>⋮</b> del navegador → <b>Agregar a pantalla principal</b>.</span>;

  return (
    <div className="install" role="note">
      <div className="installtxt">{body}</div>
      <button className="link" onClick={hide} aria-label="Cerrar aviso">✕</button>
    </div>
  );
}
