import { useEffect, useState } from "react";
import { api, isNetworkError, todayAR } from "../lib/api";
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
    </main>
  );
}
