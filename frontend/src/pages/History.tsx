import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { api, Day, fmtMM, Gauge, isNetworkError, lastGauge, Month, NeighborCheck, Normal, Summary, WeatherEventT, todayAR } from "../lib/api";
import {
  addMonths, cumulative, daysBetween, monthEnd, monthGrid, monthLabel, monthStart, Preset, PRESETS, presetRange,
  rainClass, shortDate,
} from "../lib/period";

type View = "cal" | "graf" | "tabla" | "mes";
const VIEWS: { id: View; label: string }[] = [
  { id: "cal", label: "Calendario" }, { id: "graf", label: "Gráfico" }, { id: "tabla", label: "Tabla" }, { id: "mes", label: "Por mes" },
];
import { dayLabel, dayText } from "../lib/reading";
import { intensityLabel, kindOf } from "../lib/events";
import GaugeSelect from "../components/GaugeSelect";
import MonthCard from "../components/MonthCard";

export default function History() {
  const today = todayAR();
  const [gauges, setGauges] = useState<Gauge[]>([]);
  const [gid, setGid] = useState(lastGauge.get());
  const [preset, setPreset] = useState<Preset>("30d");
  const [range, setRange] = useState<[string, string]>(presetRange("30d", today));
  const [view, setView] = useState<View>("cal");
  const [calMonth, setCalMonth] = useState(monthStart(today));
  const [days, setDays] = useState<Day[]>([]);
  const [calDays, setCalDays] = useState<Day[]>([]);
  const [months, setMonths] = useState<Month[]>([]);
  const [sum, setSum] = useState<Summary | null>(null);
  const [err, setErr] = useState("");
  const [checks, setChecks] = useState<Record<string, NeighborCheck>>({});
  const [norm, setNorm] = useState<Normal>(null);
  const [evs, setEvs] = useState<WeatherEventT[]>([]);

  useEffect(() => { api.gauges().then(({ list }) => { setGauges(list); if (!list.find((g) => g.id === gid) && list[0]) setGid(list[0].id); }); }, []);

  function choose(p: Preset) {
    setPreset(p);
    if (p !== "custom") { const r = presetRange(p, today); setRange(r); setCalMonth(monthStart(r[1])); }
  }

  const [from, to] = range;
  const validRange = from <= to && to <= today && daysBetween(from, to) <= 3660;

  useEffect(() => {
    if (!gid || !validRange) return;
    lastGauge.set(gid); setErr("");
    Promise.all([api.daily(gid, from, to), api.summary(gid, from, to), api.monthly(gid, from, to)])
      .then(([d, s, m]) => { setDays(d); setSum(s); setMonths(m); })
      .catch((e) => setErr(isNetworkError(e) ? "El historial necesita conexión. Las lecturas pendientes se ven en Cargar." : e.message));
    api.neighbors(gid, from, to).then((l) => setChecks(Object.fromEntries(l.map((c) => [c.date, c])))).catch(() => setChecks({}));
    setNorm(null);
    api.events(gid, from, to).then(setEvs).catch(() => setEvs([]));
    if (daysBetween(from, to) <= 366) api.normal(gid, from, to).then(setNorm).catch(() => setNorm(null));
  }, [gid, from, to]);

  useEffect(() => {
    if (!gid || calMonth > today) return;
    const end = monthEnd(calMonth) < today ? monthEnd(calMonth) : today;
    api.daily(gid, calMonth, end).then(setCalDays).catch(() => setCalDays([]));
  }, [gid, calMonth]);

  async function csv() {
    try {
      const txt = await api.csv(gid, from, to);
      const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([txt], { type: "text/csv" }));
      const g = gauges.find((x) => x.id === gid);
      a.download = `lluvia_${g?.code ?? "pluviometro"}_${from}_${to}.csv`; a.click(); URL.revokeObjectURL(a.href);
    } catch (e) { setErr(isNetworkError(e) ? "La descarga necesita conexión." : "No se pudo descargar."); }
  }

  if (!gauges.length) return <main className="wrap"><h1>Historial</h1><p className="mut">Todavía no hay pluviómetros.</p></main>;

  return (
    <main className="wrap">
      <h1>Historial</h1>
      <div className="card">
        <GaugeSelect label="Pluviómetro" gauges={gauges} value={gid} onChange={setGid} />
        <div className="chips" role="group" aria-label="Período">
          {PRESETS.map((p) => <button key={p.id} type="button" aria-pressed={preset === p.id}
            className={"chip" + (preset === p.id ? " on" : "")} onClick={() => choose(p.id)}>{p.label}</button>)}
        </div>
        {preset === "custom" && (
          <div className="grid2">
            <label>Desde<input type="date" value={from} max={to} onChange={(e) => setRange([e.target.value, to])} /></label>
            <label>Hasta<input type="date" value={to} min={from} max={today} onChange={(e) => setRange([from, e.target.value])} /></label>
          </div>)}
        {!validRange && <p className="err">Revisá las fechas: hasta 10 años y sin fechas futuras.</p>}
      </div>

      {err && <p className="warn">{err}</p>}

      {sum && !err && (
        <section className="summary" aria-label="Resumen del período">
          <p className="big"><b>{fmtMM(sum.total_observed_mm)} mm</b> acumulado observado</p>
          <p className="cov">{sum.days_with_data}/{sum.days_in_period} días con dato ({sum.coverage_pct.toLocaleString("es-AR")} %)
            {sum.days_missing > 0 && <> · <span className="err">{sum.days_missing} sin medición</span></>}</p>
          <div className="mini">
            <div><b>{sum.days_with_rain}</b><span>días con lluvia</span></div>
            <div><b>{sum.days_zero}</b><span>días con 0 mm</span></div>
            <div><b>{sum.max_daily_mm ? fmtMM(sum.max_daily_mm) : "—"}</b><span>máximo diario (mm)</span></div>
            <div><b>{sum.mean_per_observed_day_mm ? fmtMM(sum.mean_per_observed_day_mm) : "—"}</b><span>promedio por día con dato (mm)</span></div>
          </div>
          {sum.days_missing > 0 && <p className="mut">El acumulado solo suma días medidos. Los días sin medición no se cuentan como 0 mm.</p>}
          {norm && <NormalLine n={norm} total={Number(sum.total_observed_mm)} coverage={sum.coverage_pct} />}
          {evs.length > 0 && (
            <ul className="evlist" aria-label="Granizo, helada y viento del período">{evs.map((e) => (
              <li key={e.id}><span>{kindOf(e.kind).icon} <b>{shortDate(e.observation_date)}</b> · {kindOf(e.kind).label} {intensityLabel(e.intensity)}{e.comment ? ` · ${e.comment}` : ""}</span></li>))}
            </ul>)}
        </section>)}

      <div className="tabs" role="tablist">
        {VIEWS.map((v) => <button key={v.id} role="tab" aria-selected={view === v.id} className={"tab" + (view === v.id ? " on" : "")}
          onClick={() => setView(v.id)}>{v.label}</button>)}
      </div>

      {view === "cal" && <Calendar month={calMonth} days={calDays} today={today}
        onPrev={() => setCalMonth(addMonths(calMonth, -1))} onNext={() => setCalMonth(addMonths(calMonth, 1))} />}
      {view === "cal" && gauges.find((x) => x.id === gid) && <MonthCard gauge={gauges.find((x) => x.id === gid)!} month={calMonth} />}
      {view === "graf" && <Chart days={days} />}
      {view === "tabla" && (
        <table className="hist"><thead><tr><th>Fecha</th><th className="n">mm</th><th>Estado</th><th title="REM: Red de Estaciones Meteorológicas de San Luis">REM cercana</th></tr></thead>
          <tbody>{[...days].reverse().map((d) => (
            <tr key={d.date} className={d.status === "MISSING" ? "missing" : ""}>
              <td>{d.date}</td><td className="n">{dayText(d)}</td><td>{dayLabel(d)}</td><td><Rem c={checks[d.date]} /></td>
            </tr>))}</tbody></table>)}
      {view === "mes" && <Monthly months={months} />}

      <div className="row" style={{ marginTop: 16 }}>
        <button className="sec" onClick={csv} disabled={!validRange}>Descargar CSV del período</button>
      </div>
    </main>
  );
}

function Calendar({ month, days, today, onPrev, onNext }: { month: string; days: Day[]; today: string; onPrev: () => void; onNext: () => void }) {
  const byDate = new Map(days.map((d) => [d.date, d]));
  const total = days.reduce((a, d) => a + (d.status === "RECORDED_RAIN" || d.status === "RECORDED_ZERO" ? Number(d.rainfall_mm) : 0), 0);
  const withData = days.filter((d) => d.status === "RECORDED_RAIN" || d.status === "RECORDED_ZERO").length;
  return (
    <section className="cal" aria-label={`Calendario de ${monthLabel(month, true)}`}>
      <div className="row between">
        <button className="sec" onClick={onPrev} aria-label="Mes anterior">‹</button>
        <div className="calh"><b>{monthLabel(month, true)}</b>
          <span className="mut">{fmtMM(total)} mm · {withData}/{days.length} días con dato</span></div>
        <button className="sec" onClick={onNext} disabled={addMonths(month, 1) > today} aria-label="Mes siguiente">›</button>
      </div>
      <div className="grid7">
        {["L", "M", "M", "J", "V", "S", "D"].map((d, i) => <div key={i} className="dow">{d}</div>)}
        {monthGrid(month).map((iso, i) => {
          if (!iso) return <div key={i} />;
          const d = byDate.get(iso);
          if (iso > today || !d) return <div key={i} className="cell fut"><span>{Number(iso.slice(8))}</span></div>;
          const c = rainClass(d);
          return (
            <div key={i} className={`cell r${c}${iso === today ? " hoy" : ""}`} title={`${iso}: ${dayLabel(d)}`}>
              <span>{Number(iso.slice(8))}</span>
              <b>{c === -1 ? (d.status === "REPORTED_RAIN" ? "💧" : d.status === "REPORTED_DRY" ? "·" : "—") : dayText(d)}</b>
            </div>);
        })}
      </div>
      <div className="legend" aria-label="Referencias">
        <span className="sw r-1">—</span>Sin medición <span className="sw r0">0</span>0 mm
        <span className="sw r1" />&lt;5 <span className="sw r2" />5–15 <span className="sw r3" />15–30 <span className="sw r4" />30–60 <span className="sw r5" />≥60 mm
      </div>
    </section>
  );
}

function Chart({ days }: { days: Day[] }) {
  const box = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(340);
  useLayoutEffect(() => {
    if (!box.current) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(280, e.contentRect.width)));
    ro.observe(box.current); return () => ro.disconnect();
  }, []);
  if (!days.length) return <p className="mut">Sin datos en el período.</p>;
  const pts = cumulative(days);
  const H = 260, pl = 36, pr = 40, pt = 14, pb = 26, iw = w - pl - pr, ih = H - pt - pb;
  const maxD = Math.max(1, ...pts.map((p) => p.daily ?? 0));
  const maxA = Math.max(1, pts[pts.length - 1].acc);
  const bw = iw / pts.length;
  const x = (i: number) => pl + i * bw;
  const yD = (v: number) => pt + ih - (v / maxD) * ih;
  const yA = (v: number) => pt + ih - (v / maxA) * ih;
  const line = pts.map((p, i) => `${i ? "L" : "M"}${(x(i) + bw / 2).toFixed(1)},${yA(p.acc).toFixed(1)}`).join("");
  const step = Math.ceil(pts.length / (w < 520 ? 5 : 9));
  return (
    <section>
      <div ref={box} className="chart">
        <svg width={w} height={H} role="img" aria-label="Lluvia diaria en barras y acumulado en línea">
          {[0, 0.5, 1].map((f) => <g key={f}>
            <line x1={pl} x2={w - pr} y1={pt + ih * (1 - f)} y2={pt + ih * (1 - f)} className="grid" />
            <text x={pl - 6} y={pt + ih * (1 - f) + 4} textAnchor="end" className="ax">{Math.round(maxD * f)}</text>
            <text x={w - pr + 6} y={pt + ih * (1 - f) + 4} className="ax acc">{Math.round(maxA * f)}</text>
          </g>)}
          {pts.map((p, i) => p.missing
            ? <rect key={i} x={x(i)} y={pt} width={Math.max(1, bw)} height={ih} className="miss" />
            : p.daily ? <rect key={i} x={x(i) + bw * 0.15} y={yD(p.daily)} width={Math.max(1, bw * 0.7)} height={pt + ih - yD(p.daily)} className="bar" /> : null)}
          <path d={line} className="accl" />
          {pts.map((p, i) => i % step === 0 || i === pts.length - 1
            ? <text key={"t" + i} x={x(i) + bw / 2} y={H - 8} textAnchor="middle" className="ax">{shortDate(p.date)}</text> : null)}
        </svg>
      </div>
      <p className="legend"><span className="sw bar" /> mm por día (eje izq.) <span className="sw accl" /> acumulado (eje der.)
        <span className="sw miss" /> sin medición</p>
    </section>
  );
}

function Monthly({ months }: { months: Month[] }) {
  if (!months.length) return <p className="mut">Sin datos en el período.</p>;
  const max = Math.max(1, ...months.map((m) => Number(m.total_observed_mm)));
  return (
    <section>
      <div className="mbars">
        {months.map((m) => (
          <div key={m.month} className="mrow">
            <span className="ml">{monthLabel(m.month)}</span>
            <div className="mtrack"><i style={{ width: `${(Number(m.total_observed_mm) / max) * 100}%` }} className={m.complete ? "" : "inc"} /></div>
            <span className="n">{m.days_with_data ? <><b>{fmtMM(m.total_observed_mm)}</b> mm</> : <span className="mut">sin datos</span>}</span>
            <span className={"mcov" + (m.complete ? "" : " err")}>{m.days_with_data}/{m.days_in_period} días con dato{m.complete ? "" : m.days_with_data ? " · incompleto" : ""}</span>
          </div>))}
      </div>
      <p className="mut">Barras rayadas = meses con días sin medición: su acumulado es parcial y no conviene compararlo con meses completos.</p>
    </section>
  );
}

function Rem({ c }: { c?: NeighborCheck }) {
  if (!c || c.verdict === "SIN_REFERENCIA") return <span style={{ color: "#888" }}>—</span>;
  const t = `${c.station} (${c.km} km, ${c.window}): ${Number(c.rem_mm).toLocaleString("es-AR")} mm`;
  return c.verdict === "COINCIDE"
    ? <span title={t}>✓ {Number(c.rem_mm).toLocaleString("es-AR")}</span>
    : <span style={{ color: "#a15c00", fontWeight: 600 }} title={t}>≠ {Number(c.rem_mm).toLocaleString("es-AR")} · distinto</span>;
}

/** Comparación con la lluvia normal de la estación REM más cercana (D52). */
function NormalLine({ n, total, coverage }: { n: NonNullable<Normal>; total: number; coverage: number }) {
  const mean = Number(n.mean_mm);
  const f = (v: number | string) => Number(v).toLocaleString("es-AR", { maximumFractionDigits: 0 });
  const pct = mean > 0 ? Math.round((total / mean - 1) * 100) : null;
  const ok = coverage >= 80 && pct !== null;
  return (
    <div className="normal" role="note">
      <p><b>Normal para estas fechas: {f(mean)} mm</b>{ok && <> · este período: <b className={pct! < -10 ? "seco" : pct! > 10 ? "humedo" : ""}>
        {pct! > 0 ? "+" : ""}{pct} %</b> {Math.abs(pct!) <= 10 ? "(dentro de lo normal)" : pct! < 0 ? "(más seco)" : "(más lluvioso)"}</>}</p>
      <p className="mut">Media de {n.years} años ({n.first_year}–{n.last_year}) en la estación REM {n.station} ({String(n.km).replace(".", ",")} km), entre {f(n.min_mm)} y {f(n.max_mm)} mm.
        {!ok && " Para comparar en %, hacen falta lecturas en al menos el 80 % de los días."} REM: Red de Estaciones Meteorológicas de San Luis.</p>
    </div>);
}
