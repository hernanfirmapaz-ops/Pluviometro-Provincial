import { useEffect, useState } from "react";
import { api, isNetworkError, RemRun, todayAR } from "../lib/api";
import { daysBetween, Preset, PRESETS, presetRange } from "../lib/period";

/** Panel del administrador: todos los datos de la red, con coordenadas exactas, para usar como fuente. */
export default function Admin() {
  const today = todayAR();
  const [st, setSt] = useState<Awaited<ReturnType<typeof api.adminStats>> | null>(null);
  const [preset, setPreset] = useState<Preset>("12m");
  const [range, setRange] = useState<[string, string]>(presetRange("12m", today));
  const [msg, setMsg] = useState("");

  useEffect(() => { api.adminStats().then(setSt).catch((e) => setMsg(isNetworkError(e) ? "Necesita conexión." : e.message)); }, []);
  const [from, to] = range;
  const ok = from <= to && to <= today && daysBetween(from, to) <= 3660;

  async function download() {
    setMsg("Preparando…");
    try {
      const txt = await api.adminCsv(from, to);
      const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([txt], { type: "text/csv" }));
      a.download = `red_lluvias_${from}_${to}.csv`; a.click(); URL.revokeObjectURL(a.href);
      setMsg(`Listo: ${Math.max(0, txt.trim().split("\n").length - 2)} mediciones.`);
    } catch (e) { setMsg(isNetworkError(e) ? "La descarga necesita conexión." : "No se pudo descargar."); }
  }

  return (
    <main className="wrap">
      <h1>Administración de la red</h1>
      {st && <section className="mini adminstats">
        <div><b>{st.users}</b><span>usuarios</span></div>
        <div><b>{st.gauges}</b><span>pluviómetros ({st.gauges_public} en el mapa)</span></div>
        <div><b>{st.observations}</b><span>mediciones</span></div>
        <div><b>{st.last_observation_date ?? "—"}</b><span>última medición</span></div>
      </section>}
      <section className="card">
        <h2>Descargar todos los datos</h2>
        <p className="mut">Incluye pluviómetros privados y coordenadas exactas. Es para uso interno: no lo publiques así.</p>
        <div className="chips">{PRESETS.filter((p) => p.id !== "7d").map((p) => (
          <button key={p.id} className={"chip" + (preset === p.id ? " on" : "")} aria-pressed={preset === p.id}
            onClick={() => { setPreset(p.id); if (p.id !== "custom") setRange(presetRange(p.id, today)); }}>{p.label}</button>))}</div>
        {preset === "custom" && <div className="grid2">
          <label>Desde<input type="date" value={from} max={to} onChange={(e) => setRange([e.target.value, to])} /></label>
          <label>Hasta<input type="date" value={to} min={from} max={today} onChange={(e) => setRange([from, e.target.value])} /></label></div>}
        <div className="row"><button onClick={download} disabled={!ok}>Descargar CSV ({from} a {to})</button></div>
        {msg && <p className="mut" role="status">{msg}</p>}
        <p className="mut">Para leerlo desde tu app: misma consulta por API con tu sesión de administrador
          (<code>GET /api/v1/admin/observations.csv?from=AAAA-MM-DD&amp;to=AAAA-MM-DD</code>).</p>
      </section>
      <RemAdmin />
    </main>
  );
}

const runTxt = (r: RemRun) => {
  const u = (r.detail as { unit?: string } | null)?.unit === "días" ? "días" : "estaciones";
  const fl = ((r.detail as { flagged?: unknown[] } | null)?.flagged ?? []).length;
  return `${r.stations_ok} ${u} OK · ${r.stations_failed} sin respuesta · ${r.rows_new} días nuevos · ${r.rows_changed} corregidos` +
    `${r.rows_discarded ? ` · ${r.rows_discarded} descartados (>400 mm)` : ""}${fl ? ` · ${fl} sin respaldo de vecinas` : ""}`;
};

/** Red oficial REM: estado de la importación diaria, importar ahora y plan B (subir el CSV del portal a mano). */
function RemAdmin() {
  const [runs, setRuns] = useState<RemRun[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [sid, setSid] = useState("42");
  const load = () => api.remRuns().then(setRuns).catch(() => setRuns([]));
  useEffect(() => { load(); }, []);
  async function run(p: Promise<RemRun>, what: string) {
    setBusy(true); setMsg(`${what}…`);
    try { const r = await p; setMsg(runTxt(r)); load(); }
    catch (e) { setMsg(isNetworkError(e) ? "Necesita conexión (o el servidor no respondió a tiempo)." : (e as Error).message); }
    finally { setBusy(false); }
  }
  const last = runs?.[0];
  return (
    <section className="card">
      <h2>Red oficial REM (ULP)</h2>
      <p className="mut">Se importa sola dos veces por día: últimos 10 días de las 59 estaciones, con las horas registradas por cada una.
        {last ? ` Última: ${new Date(last.started_at).toLocaleString("es-AR", { timeZone: "America/Argentina/San_Luis",
          dateStyle: "short", timeStyle: "short" })} — ${runTxt(last)}.` : runs ? " Todavía no corrió ninguna importación." : ""}</p>
      {last && last.stations_ok === 0 && <p className="warn">La última importación no trajo datos: el servidor no alcanza
        clima.sanluis.gob.ar. Usá la carga manual de abajo.</p>}
      <div className="row"><button disabled={busy} onClick={() => run(api.remImport(10), "Importando 59 estaciones")}>Importar ahora</button></div>
      <h3>Carga manual (plan B)</h3>
      <p className="mut">Descargá el CSV de la estación en clima.sanluis.gob.ar y subilo acá. No pisa días con dato si el archivo los trae vacíos.</p>
      <div className="grid2">
        <label>N.º de estación<input inputMode="numeric" value={sid} onChange={(e) => setSid(e.target.value.replace(/\D/g, ""))} /></label>
        <label>Archivo CSV<input type="file" accept=".csv,text/csv" disabled={busy || !sid}
          onChange={(e) => { const f = e.target.files?.[0]; if (f) run(api.remUpload(sid, f), "Subiendo"); e.target.value = ""; }} /></label>
      </div>
      {msg && <p className="mut" role="status">{msg}</p>}
      <p className="attr">Datos: Red de Estaciones Meteorológicas (REM) de San Luis — Universidad de La Punta</p>
    </section>
  );
}
