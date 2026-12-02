import { FormEvent, useEffect, useState } from "react";
import { addDays, api, ApiError, Day, fmtMM, Gauge, isNetworkError, Me, queue, Summary, todayAR } from "../lib/api";
import { Pending } from "../lib/queue";

const LABEL: Record<string, string> = {
  RECORDED_RAIN: "Lluvia", RECORDED_ZERO: "0 mm registrados", MISSING: "Sin medición",
  PENDING_REVIEW: "En revisión", REJECTED: "Invalidado",
};
const PSTATUS: Record<Pending["status"], string> = {
  PENDING: "Pendiente de sincronización", CONFLICT: "Conflicto: ya hay dato ese día",
  NEEDS_CONFIRM: "Valor muy alto: confirmar", ERROR: "No se pudo guardar",
};

export default function Home({ me, online, onNewGauge }: { me: Me; online: boolean; onNewGauge: () => void }) {
  const [gauges, setGauges] = useState<Gauge[] | null>(null);
  const [gid, setGid] = useState(() => { try { return localStorage.getItem("pl_last_gauge") ?? ""; } catch { return ""; } });
  const [date, setDate] = useState(todayAR());
  const [mm, setMM] = useState("");
  const [comment, setComment] = useState("");
  const [msg, setMsg] = useState<{ t: string; ok?: boolean; warn?: boolean } | null>(null);
  const [extreme, setExtreme] = useState(false);
  const [dup, setDup] = useState<{ id: string; mm: string } | null>(null);
  const [days, setDays] = useState<Day[]>([]);
  const [sum30, setSum30] = useState<Summary | null>(null);
  const [sum7, setSum7] = useState<Summary | null>(null);
  const [histOffline, setHistOffline] = useState(false);
  const [pending, setPending] = useState<Pending[]>([]);
  const [busy, setBusy] = useState(false);

  const loadPending = () => queue.list(me.id).then(setPending);

  useEffect(() => {
    api.gauges().then(({ list }) => { setGauges(list); if (!list.find((x) => x.id === gid) && list[0]) setGid(list[0].id); })
      .catch(() => setGauges([]));
    loadPending();
    return queue.subscribe(() => { loadPending(); if (gid) refresh(); });
  }, []);
  useEffect(() => { if (gid) refresh(); }, [gid, online]);

  async function refresh() {
    if (!gid) return;
    const t = todayAR();
    try {
      const [d, s30, s7] = await Promise.all([api.daily(gid, addDays(t, -29), t), api.summary(gid, addDays(t, -29), t),
        api.summary(gid, addDays(t, -6), t)]);
      setDays(d.reverse()); setSum30(s30); setSum7(s7); setHistOffline(false);
      try { localStorage.setItem("pl_hist_" + gid, JSON.stringify({ d, s30, s7, at: new Date().toISOString() })); } catch {}
    } catch (e) {
      if (!isNetworkError(e)) return;
      setHistOffline(true);
      try { // última copia vista con señal
        const c = JSON.parse(localStorage.getItem("pl_hist_" + gid) ?? "null");
        if (c) { setDays(c.d); setSum30(c.s30); setSum7(c.s7); }
      } catch {}
    }
  }

  async function submit(e: FormEvent | null, confirm = false) {
    e?.preventDefault(); setMsg(null); setDup(null); setBusy(true);
    const g = gauges!.find((x) => x.id === gid)!;
    try {
      const r = await queue.submit({ client_operation_id: crypto.randomUUID(), user_id: me.id, gauge_id: gid,
        gauge_name: g.name, observation_date: date, rainfall_mm: mm.trim().replace(",", "."), comment: comment || null, confirm_extreme: confirm });
      try { localStorage.setItem("pl_last_gauge", gid); } catch {}
      if (r.result === "synced") {
        setMsg({ ok: true, t: `Guardado: ${fmtMM(r.obs.rainfall_mm)} mm el ${r.obs.observation_date} en ${g.name}.` });
      } else if (r.result === "queued") {
        setMsg({ warn: true, t: `Sin conexión: ${mm} mm del ${date} quedó guardado en este celular. Se enviará solo cuando vuelva la señal.` });
      } else if (r.result === "extreme") { setExtreme(true); setMsg({ t: r.message }); return; }
      else if (r.result === "conflict") { setDup({ id: r.existing.id, mm: r.existing.rainfall_mm }); setMsg({ t: r.message }); return; }
      else { setMsg({ t: r.message }); return; }
      setMM(""); setComment(""); setExtreme(false); refresh();
    } finally { setBusy(false); }
  }

  async function correct(obsId: string, value: string, done?: () => void) {
    const reason = window.prompt?.("Motivo de la corrección:") ?? "";
    if (reason.trim().length < 3) { setMsg({ t: "Escribí un motivo (mínimo 3 letras)." }); return; }
    try {
      await api.correct(obsId, value, reason);
      setMsg({ ok: true, t: "Corrección guardada. El valor anterior quedó en el historial." });
      setDup(null); setMM(""); done?.(); refresh();
    } catch (err) {
      setMsg({ t: isNetworkError(err) ? "Las correcciones necesitan conexión. Probá cuando haya señal."
        : err instanceof Error ? err.message : "Error." });
    }
  }

  async function downloadCsv() {
    try {
      const t = todayAR(); const txt = await api.csv(gid, addDays(t, -364), t);
      const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([txt], { type: "text/csv" }));
      a.download = `lluvia_${t}.csv`; a.click(); URL.revokeObjectURL(a.href);
    } catch (e) { setMsg({ t: isNetworkError(e) ? "La descarga necesita conexión." : "No se pudo descargar." }); }
  }

  if (gauges === null) return <main className="wrap"><p className="mut">Cargando…</p></main>;
  if (!gauges.length) return (
    <main className="wrap"><h1>Bienvenido, {me.display_name}</h1>
      {online ? <><p>Para empezar, agregá tu primer pluviómetro.</p><button onClick={onNewGauge}>Agregar pluviómetro</button></>
        : <p className="warn">Sin conexión. Para agregar el primer pluviómetro necesitás señal.</p>}</main>);

  const g = gauges.find((x) => x.id === gid);
  const pendingDays = new Set(pending.filter((p) => p.gauge_id === gid).map((p) => p.observation_date));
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
          <button disabled={busy}>Guardar</button>
          <button type="button" className="sec" onClick={() => setMM("0")}>No llovió (0 mm)</button>
          {extreme && <button type="button" className="danger" onClick={() => submit(null, true)}>Confirmar valor alto</button>}
          {dup && <button type="button" className="sec" onClick={() => correct(dup.id, mm)}>Corregir {fmtMM(dup.mm)} → {mm || "?"} mm</button>}
        </div>
        {msg && <p className={msg.ok ? "ok" : msg.warn ? "warn" : "err"} role="status">{msg.t}</p>}
      </form>

      {pending.length > 0 && (
        <section className="card pending" aria-live="polite">
          <div className="row between"><h2>En este celular · {pending.length} sin sincronizar</h2>
            {online && <button className="sec" onClick={() => queue.sync(me.id, true)}>Reintentar ahora</button>}</div>
          {pending.map((p) => (
            <div key={p.client_operation_id} className="prow">
              <div><b>{fmtMM(p.rainfall_mm)} mm</b> · {p.observation_date} · {p.gauge_name}
                <div className={p.status === "PENDING" ? "mut" : "err"}>{PSTATUS[p.status]}
                  {p.status === "CONFLICT" && p.existing ? ` (guardado: ${fmtMM(p.existing.rainfall_mm)} mm)` : ""}
                  {p.message && p.status === "PENDING" ? ` · ${p.message}` : ""}</div></div>
              <div className="row">
                {p.status === "NEEDS_CONFIRM" && <button className="danger" onClick={() => queue.confirmExtreme(me.id, p.client_operation_id)}>Confirmar</button>}
                {p.status === "CONFLICT" && p.existing && <button className="sec" onClick={() =>
                  correct(p.existing!.id, p.rainfall_mm, () => queue.discard(p.client_operation_id))}>Usar {fmtMM(p.rainfall_mm)}</button>}
                {p.status !== "PENDING" && <button className="sec" onClick={() => queue.discard(p.client_operation_id)}>Descartar</button>}
              </div>
            </div>))}
        </section>)}

      <section className="kpis">
        <div><b>{sum7 ? fmtMM(sum7.total_observed_mm) : "—"} mm</b><span>Últimos 7 días · {sum7?.days_with_data ?? 0}/7 con dato</span></div>
        <div><b>{sum30 ? fmtMM(sum30.total_observed_mm) : "—"} mm</b><span>Últimos 30 días · {sum30?.days_with_data ?? 0}/30 con dato</span></div>
        <div><b>{sum30?.max_daily_mm ? fmtMM(sum30.max_daily_mm) + " mm" : "—"}</b><span>Máximo diario (30 d)</span></div>
        <div><b>{sum30?.days_missing ?? "—"}</b><span>Días sin medición (30 d)</span></div>
      </section>
      {histOffline && <p className="warn">Sin conexión: los totales e historial son de la última vez que hubo señal y no incluyen lo pendiente.</p>}

      <div className="row between"><h2>Historial · últimos 30 días</h2>
        <button className="sec" onClick={onNewGauge} disabled={!online}>+ Pluviómetro</button>
        <button className="sec" onClick={downloadCsv} disabled={!online}>Descargar CSV (12 meses)</button></div>
      <table className="hist"><thead><tr><th>Fecha</th><th className="n">mm</th><th>Estado</th></tr></thead>
        <tbody>{days.map((d) => (
          <tr key={d.date} className={d.status === "MISSING" ? "missing" : ""}>
            <td>{d.date}</td><td className="n">{d.status === "MISSING" ? "—" : fmtMM(d.rainfall_mm)}</td>
            <td>{LABEL[d.status]}{pendingDays.has(d.date) ? " · hay una lectura pendiente" : ""}</td>
          </tr>))}</tbody></table>
      <p className="mut">"Sin medición" no se cuenta como 0 mm en los acumulados.</p>
    </main>
  );
}
