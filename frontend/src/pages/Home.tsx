import { FormEvent, useEffect, useState } from "react";
import { Spinner } from "../components/Loading";
import EventsCard from "../components/Events";
import GaugeSelect from "../components/GaugeSelect";
import RainAlerts from "../components/RainAlerts";
import { addDays, api, Day, fmtMM, Gauge, isNetworkError, Me, NeighborCheck, queue, Summary, todayAR } from "../lib/api";
import { NewReading, Pending } from "../lib/queue";
import { containerMM, dayLabel, dayText, instrumentLabel, INTENSITY, Qualifier } from "../lib/reading";
import { ShareButtons } from "../components/Share";

type Kind = "measured" | "trace" | "rain" | "dry";
const PSTATUS: Record<Pending["status"], string> = {
  PENDING: "Pendiente de sincronización", CONFLICT: "Conflicto: ya hay dato ese día",
  NEEDS_CONFIRM: "Valor muy alto: confirmar", ERROR: "No se pudo guardar",
};

export default function Home({ me, online, onNewGauge, onHistory }: { me: Me; online: boolean; onNewGauge: () => void; onHistory: () => void }) {
  const [gauges, setGauges] = useState<Gauge[] | null>(null);
  const [gid, setGid] = useState(() => { try { return localStorage.getItem("pl_last_gauge") ?? ""; } catch { return ""; } });
  const [date, setDate] = useState(todayAR());
  const [mm, setMM] = useState("");
  const [vol, setVol] = useState("");
  const [overflow, setOverflow] = useState(false);
  const [intensity, setIntensity] = useState<Qualifier | null>(null);
  const [comment, setComment] = useState("");
  const [msg, setMsg] = useState<{ t: string; ok?: boolean; warn?: boolean } | null>(null);
  const [rem, setRem] = useState<NeighborCheck | null>(null);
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

  /** Arma la lectura según el medidor: mm medidos (con rebalse), "menos de 1 mm", o reporte sin medir. */
  function reading(g: Gauge, kind: Kind, confirm: boolean): { r: NewReading; text: string } | string {
    const base = { client_operation_id: crypto.randomUUID(), user_id: me.id, gauge_id: g.id, gauge_name: g.name,
      observation_date: date, comment: comment || null, confirm_extreme: confirm };
    if (kind === "rain" || kind === "dry") {
      const q = kind === "rain" ? intensity : null;
      return { r: { ...base, rainfall_mm: "0", measurement_status: kind === "rain" ? "REPORTED_RAIN" : "REPORTED_DRY", reading_qualifier: q },
        text: dayLabel({ status: kind === "rain" ? "REPORTED_RAIN" : "REPORTED_DRY", rainfall_mm: null, qualifier: q }) };
    }
    if (kind === "trace") return { r: { ...base, rainfall_mm: "0", reading_qualifier: "TRACE" }, text: "llovió menos de 1 mm" };
    let value = mm.trim().replace(",", ".");
    if (g.instrument === "CONTAINER") {
      const v = containerMM(Number(vol.replace(",", ".")), Number(g.orifice_diameter_cm));
      if (v === null || vol.trim() === "") return "Ingresá el volumen de agua en ml.";
      value = String(v);
      base.comment = [`Volumen ${vol} ml, boca ${g.orifice_diameter_cm} cm`, comment].filter(Boolean).join(" · ");
    }
    if (!/^[0-9]+(\.[0-9]+)?$/.test(value)) return "Ingresá los mm, por ejemplo 12,4.";
    const q = overflow && Number(value) > 0 ? "OVERFLOW" : null;
    return { r: { ...base, rainfall_mm: value, reading_qualifier: q }, text: (q ? "al menos " : "") + `${fmtMM(value)} mm` };
  }

  async function submit(e: FormEvent | null, confirm = false, kind: Kind = "measured") {
    e?.preventDefault(); setMsg(null); setDup(null); setRem(null);
    const g = gauges!.find((x) => x.id === gid)!;
    const built = reading(g, kind, confirm);
    if (typeof built === "string") { setMsg({ t: built }); return; }
    setBusy(true);
    try {
      const r = await queue.submit(built.r);
      try { localStorage.setItem("pl_last_gauge", gid); } catch {}
      if (r.result === "synced") {
        setMsg({ ok: true, t: `Guardado: ${built.text} el ${date} en ${g.name}.` });
        // Control contra la REM más cercana, al instante (D47/D50). Nunca bloquea: si falla, no se muestra nada.
        api.neighbors(gid, date, date, true).then((l) => setRem(l[0] ?? null)).catch(() => {});
      } else if (r.result === "queued") {
        setMsg({ warn: true, t: `Sin conexión: ${built.text} del ${date} quedó guardado en este celular. Se enviará solo cuando vuelva la señal, aunque cierres la app.` });
      } else if (r.result === "extreme") { setExtreme(true); setMsg({ t: r.message }); return; }
      else if (r.result === "conflict") { setDup({ id: r.existing.id, mm: r.existing.rainfall_mm }); setMsg({ t: r.message }); return; }
      else { setMsg({ t: r.message }); return; }
      setMM(""); setVol(""); setOverflow(false); setIntensity(null); setComment(""); setExtreme(false); refresh();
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

  if (gauges === null) return <main className="wrap"><Spinner /></main>;
  if (!gauges.length) return (
    <main className="wrap"><h1>Bienvenido, {me.display_name}</h1>
      {online ? <><p>Para empezar, agregá tu punto de medición. No hace falta pluviómetro: sirve una lata, un balde, o incluso
        avisar solo si llovió.</p><button onClick={onNewGauge}>Agregar punto de medición</button></>
        : <p className="warn">Sin conexión. Para agregar el primer punto de medición necesitás señal.</p>}</main>);

  const g = gauges.find((x) => x.id === gid);
  const pendingDays = new Set(pending.filter((p) => p.gauge_id === gid).map((p) => p.observation_date));
  return (
    <main className="wrap">
      {online && <RainAlerts onPick={(id) => { setGid(id); setDate(todayAR()); }} />}
      <form className="card" onSubmit={(e) => submit(e)}>
        <h1>Registrar lluvia</h1>
        <GaugeSelect label="Punto de medición" gauges={gauges} value={gid} onChange={setGid} />
        {g && <p className="mut">Mide con: {instrumentLabel(g.instrument)}{g.instrument === "CONTAINER" ? ` · boca ${g.orifice_diameter_cm} cm` : ""}</p>}
        {g?.warnings.map((w) => <p key={w} className="warn">⚠ {w}</p>)}
        <label>Fecha<input type="date" value={date} max={todayAR()} onChange={(e) => setDate(e.target.value)} required /></label>

        {g?.instrument === "NONE" ? <>
          <p className="mut">Sin medidor: avisá si llovió. Sirve para saber dónde llovió; no se suma como milímetros.</p>
          <div className="chips" role="group" aria-label="Cuánto llovió (opcional)">
            {INTENSITY.map((x) => <button type="button" key={x.id} className={"chip" + (intensity === x.id ? " on" : "")}
              aria-pressed={intensity === x.id} onClick={() => setIntensity(intensity === x.id ? null : x.id)}>{x.label}</button>)}
          </div>
          <div className="row">
            <button type="button" disabled={busy} onClick={() => submit(null, false, "rain")}>Llovió</button>
            <button type="button" className="sec" disabled={busy} onClick={() => submit(null, false, "dry")}>No llovió</button>
          </div>
        </> : <>
          {g?.instrument === "CONTAINER" ? (
            <label>Agua juntada<span className="mmwrap"><input className="mm" inputMode="decimal" value={vol} required
              onChange={(e) => { setVol(e.target.value); setExtreme(false); setDup(null); }} placeholder="0" pattern="[0-9]+([.,][0-9]+)?" />
              <b>ml</b></span>
              <span className="mut">= {(() => { const v = containerMM(Number(vol.replace(",", ".")), Number(g.orifice_diameter_cm)); return vol && v !== null ? fmtMM(v) : "—"; })()} mm</span></label>
          ) : (
            <label>Lluvia<span className="mmwrap"><input className="mm" inputMode="decimal" value={mm} required
              onChange={(e) => { setMM(e.target.value); setExtreme(false); setDup(null); }} placeholder="0,0" pattern="[0-9]+([.,][0-9]+)?" />
              <b>mm</b></span></label>)}
          {g?.instrument !== "RAIN_GAUGE" && <label className="check"><input type="checkbox" checked={overflow} onChange={(e) => setOverflow(e.target.checked)} />
            <span>Rebalsó (llovió al menos esto)</span></label>}
          <label>Comentario (opcional)<input value={comment} onChange={(e) => setComment(e.target.value)} maxLength={2000} /></label>
          <div className="row">
            <button disabled={busy}>Guardar</button>
            <button type="button" className="sec" onClick={() => { setMM("0"); setVol("0"); }}>No llovió (0 mm)</button>
            <button type="button" className="sec" disabled={busy} onClick={() => submit(null, false, "trace")}>Llovió menos de 1 mm</button>
            <button type="button" className="sec" disabled={busy} onClick={() => submit(null, false, "rain")}>Llovió, no medí</button>
            {extreme && <button type="button" className="danger" onClick={() => submit(null, true)}>Confirmar valor alto</button>}
            {dup && <button type="button" className="sec" onClick={() => correct(dup.id, mm)}>Corregir {fmtMM(dup.mm)} → {mm || "?"} mm</button>}
          </div>
        </>}
        {msg && <p className={msg.ok ? "ok" : msg.warn ? "warn" : "err"} role="status">{msg.t}</p>}
        {rem && rem.verdict !== "SIN_REFERENCIA" && <RemCheck c={rem} />}
      </form>
      {g && online && <EventsCard gid={g.id} date={date} />}

      {pending.length > 0 && (
        <section className="card pending" aria-live="polite">
          <div className="row between"><h2>En este celular · {pending.length} sin sincronizar</h2>
            {online && <button className="sec" onClick={() => queue.sync(me.id, true)}>Reintentar ahora</button>}</div>
          {pending.map((p) => (
            <div key={p.client_operation_id} className="prow">
              <div><b>{p.measurement_status ? dayLabel({ status: p.measurement_status, rainfall_mm: null, qualifier: p.reading_qualifier })
                : dayText({ status: "RECORDED_RAIN", rainfall_mm: p.rainfall_mm, qualifier: p.reading_qualifier }) + " mm"}</b> · {p.observation_date} · {p.gauge_name}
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

      {g?.instrument === "NONE" ? (
        <section className="kpis">
          <div><b>{days.slice(0, 7).filter((d) => d.status === "REPORTED_RAIN").length}</b><span>Días con lluvia avisada (7 d)</span></div>
          <div><b>{days.filter((d) => d.status === "REPORTED_RAIN").length}</b><span>Días con lluvia avisada (30 d)</span></div>
          <div><b>{days.filter((d) => d.status === "MISSING").length}</b><span>Días sin aviso (30 d)</span></div>
        </section>
      ) : (
      <section className="kpis">
        <div><b>{sum7 ? fmtMM(sum7.total_observed_mm) : "—"} mm</b><span>Últimos 7 días · {sum7?.days_with_data ?? 0}/7 con dato</span></div>
        <div><b>{sum30 ? fmtMM(sum30.total_observed_mm) : "—"} mm</b><span>Últimos 30 días · {sum30?.days_with_data ?? 0}/30 con dato</span></div>
        <div><b>{sum30?.max_daily_mm ? fmtMM(sum30.max_daily_mm) + " mm" : "—"}</b><span>Máximo diario (30 d)</span></div>
        <div><b>{sum30?.days_missing ?? "—"}</b><span>Días sin medición (30 d)</span></div>
      </section>)}
      {histOffline && <p className="warn">Sin conexión: los totales e historial son de la última vez que hubo señal y no incluyen lo pendiente.</p>}

      <div className="row between"><h2>Últimos 7 días</h2>
        <button className="sec" onClick={onHistory}>Ver historial completo</button></div>
      <table className="hist"><thead><tr><th>Fecha</th><th className="n">mm</th><th>Estado</th></tr></thead>
        <tbody>{days.slice(0, 7).map((d) => (
          <tr key={d.date} className={d.status === "MISSING" ? "missing" : ""}>
            <td>{d.date}</td><td className="n">{dayText(d)}</td>
            <td>{dayLabel(d)}{pendingDays.has(d.date) ? " · hay una lectura pendiente" : ""}</td>
          </tr>))}</tbody></table>
      <p className="mut">"Sin medición" no se cuenta como 0 mm en los acumulados.</p>

      <section className="card invite">
        <h2>Sumá productores a la red</h2>
        <p className="mut">Mientras más pluviómetros, mejor el mapa de lluvias de la provincia.</p>
        <ShareButtons kind="invitar" />
      </section>
    </main>
  );
}

/** Resultado del control contra la estación oficial más cercana, justo después de guardar. */
function RemCheck({ c }: { c: NeighborCheck }) {
  const mm = Number(c.rem_mm).toLocaleString("es-AR");
  const where = `${c.station} (${String(c.km).replace(".", ",")} km, ${c.window})`;
  return c.verdict === "COINCIDE"
    ? <p className="check-rem ok" role="status">✓ Parecido a la estación REM {where}: {mm} mm.</p>
    : <p className="check-rem warn" role="status">≠ Distinto a la estación REM {where}: {mm} mm. Si anotaste mal, corregilo; si no, está bien así: las lluvias de verano cambian mucho en pocos km.</p>;
}
