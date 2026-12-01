import { FormEvent, useEffect, useState } from "react";
import { addDays, api, ApiError, Day, fmtMM, Gauge, Summary, todayAR } from "../lib/api";

const LABEL: Record<string, string> = {
  RECORDED_RAIN: "Lluvia", RECORDED_ZERO: "0 mm registrados", MISSING: "Sin medición",
  PENDING_REVIEW: "En revisión", REJECTED: "Invalidado",
};

export default function Home({ onNewGauge }: { onNewGauge: () => void }) {
  const [gauges, setGauges] = useState<Gauge[] | null>(null);
  const [gid, setGid] = useState(() => { try { return localStorage.getItem("pl_last_gauge") ?? ""; } catch { return ""; } });
  const [date, setDate] = useState(todayAR());
  const [mm, setMM] = useState("");
  const [comment, setComment] = useState("");
  const [msg, setMsg] = useState<{ t: string; ok?: boolean } | null>(null);
  const [extreme, setExtreme] = useState(false);
  const [dup, setDup] = useState<{ id: string; mm: string } | null>(null);
  const [days, setDays] = useState<Day[]>([]);
  const [sum30, setSum30] = useState<Summary | null>(null);
  const [sum7, setSum7] = useState<Summary | null>(null);

  useEffect(() => { api.gauges().then((g) => { setGauges(g); if (!g.find((x) => x.id === gid) && g[0]) setGid(g[0].id); }); }, []);
  useEffect(() => { if (gid) refresh(); }, [gid]);

  async function refresh() {
    const t = todayAR();
    const [d, s30, s7] = await Promise.all([api.daily(gid, addDays(t, -29), t), api.summary(gid, addDays(t, -29), t),
      api.summary(gid, addDays(t, -6), t)]);
    setDays(d.reverse()); setSum30(s30); setSum7(s7);
  }

  async function submit(e: FormEvent, confirm = false) {
    e.preventDefault(); setMsg(null); setDup(null);
    try {
      const o = await api.createObservation({ gauge_id: gid, observation_date: date, rainfall_mm: mm, comment: comment || null,
        client_operation_id: crypto.randomUUID(), confirm_extreme: confirm });
      try { localStorage.setItem("pl_last_gauge", gid); } catch {}
      const g = gauges!.find((x) => x.id === gid)!;
      setMsg({ ok: true, t: `Guardado: ${fmtMM(o.rainfall_mm)} mm el ${o.observation_date} en ${g.name}.` });
      setMM(""); setComment(""); setExtreme(false); refresh();
    } catch (err) {
      if (err instanceof ApiError && err.detail?.code === "EXTREME_VALUE") { setExtreme(true); setMsg({ t: err.message }); return; }
      if (err instanceof ApiError && err.detail?.code === "DUPLICATE_DAY") {
        setDup({ id: err.detail.existing.id, mm: err.detail.existing.rainfall_mm }); setMsg({ t: err.message }); return; }
      setMsg({ t: err instanceof Error ? err.message : "No se pudo guardar." });
    }
  }

  async function correct() {
    const reason = window.prompt?.("Motivo de la corrección:") ?? "";
    if (!dup || reason.trim().length < 3) return;
    try { await api.correct(dup.id, mm, reason); setMsg({ ok: true, t: "Corrección guardada. El valor anterior quedó en el historial." });
      setDup(null); setMM(""); refresh(); } catch (err) { setMsg({ t: err instanceof Error ? err.message : "Error." }); }
  }

  async function downloadCsv() {
    const t = todayAR(); const txt = await api.csv(gid, addDays(t, -364), t);
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([txt], { type: "text/csv" }));
    a.download = `lluvia_${t}.csv`; a.click(); URL.revokeObjectURL(a.href);
  }

  if (gauges === null) return <main className="wrap"><p className="mut">Cargando…</p></main>;
  if (!gauges.length) return (
    <main className="wrap"><h1>Bienvenido</h1><p>Para empezar, agregá tu primer pluviómetro.</p>
      <button onClick={onNewGauge}>Agregar pluviómetro</button></main>);

  const g = gauges.find((x) => x.id === gid);
  return (
    <main className="wrap">
      <form className="card" onSubmit={(e) => submit(e)}>
        <h1>Registrar lluvia</h1>
        <label>Pluviómetro<select value={gid} onChange={(e) => setGid(e.target.value)}>
          {gauges.map((x) => <option key={x.id} value={x.id}>{x.name} ({x.code})</option>)}</select></label>
        {g?.warnings.map((w) => <p key={w} className="warn">⚠ {w}</p>)}
        <div className="grid2">
          <label>Fecha<input type="date" value={date} max={todayAR()} onChange={(e) => setDate(e.target.value)} required /></label>
          <label>Lluvia<span className="mmwrap"><input className="mm" inputMode="decimal" value={mm} required
            onChange={(e) => { setMM(e.target.value); setExtreme(false); setDup(null); }} placeholder="0,0" pattern="[0-9]+([.,][0-9]+)?" />
            <b>mm</b></span></label>
        </div>
        <label>Comentario (opcional)<input value={comment} onChange={(e) => setComment(e.target.value)} maxLength={2000} /></label>
        <div className="row">
          <button>Guardar</button>
          <button type="button" className="sec" onClick={() => setMM("0")}>No llovió (0 mm)</button>
          {extreme && <button type="button" className="danger" onClick={(e) => submit(e as any, true)}>Confirmar valor alto</button>}
          {dup && <button type="button" className="sec" onClick={correct}>Corregir {fmtMM(dup.mm)} → {mm || "?"} mm</button>}
        </div>
        {msg && <p className={msg.ok ? "ok" : "err"} role="status">{msg.t}</p>}
      </form>

      <section className="kpis">
        <div><b>{sum7 ? fmtMM(sum7.total_observed_mm) : "—"} mm</b><span>Últimos 7 días · {sum7?.days_with_data ?? 0}/7 con dato</span></div>
        <div><b>{sum30 ? fmtMM(sum30.total_observed_mm) : "—"} mm</b><span>Últimos 30 días · {sum30?.days_with_data ?? 0}/30 con dato</span></div>
        <div><b>{sum30?.max_daily_mm ? fmtMM(sum30.max_daily_mm) + " mm" : "—"}</b><span>Máximo diario (30 d)</span></div>
        <div><b>{sum30?.days_missing ?? "—"}</b><span>Días sin medición (30 d)</span></div>
      </section>

      <div className="row between"><h2>Historial · últimos 30 días</h2>
        <button className="sec" onClick={onNewGauge}>+ Pluviómetro</button>
        <button className="sec" onClick={downloadCsv}>Descargar CSV (12 meses)</button></div>
      <table className="hist"><thead><tr><th>Fecha</th><th className="n">mm</th><th>Estado</th></tr></thead>
        <tbody>{days.map((d) => (
          <tr key={d.date} className={d.status === "MISSING" ? "missing" : ""}>
            <td>{d.date}</td><td className="n">{d.status === "MISSING" ? "—" : fmtMM(d.rainfall_mm)}</td><td>{LABEL[d.status]}</td>
          </tr>))}</tbody></table>
      <p className="mut">"Sin medición" no se cuenta como 0 mm en los acumulados.</p>
    </main>
  );
}
