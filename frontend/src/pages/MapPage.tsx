import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useMemo, useRef, useState } from "react";
import { addDays, Day, fmtMM, isNetworkError, NetworkSummary, PublicGauge, publicApi, todayAR } from "../lib/api";
import { shortDate } from "../lib/period";
import { ShareButtons } from "../components/Share";

type Metric = "day" | "d7" | "d30";
const METRICS: { id: Metric; label: string; days: number }[] = [
  { id: "day", label: "Hoy", days: 1 }, { id: "d7", label: "7 días", days: 7 }, { id: "d30", label: "30 días", days: 30 },
];
// Cortes de la escala secuencial por métrica (mm). Clase 0 = 0 mm medido; -1 = sin dato.
const BREAKS: Record<Metric, number[]> = { day: [0.1, 5, 15, 30, 60], d7: [0.1, 10, 30, 60, 120], d30: [0.1, 25, 60, 120, 200] };
const SL_BOUNDS: L.LatLngBoundsExpression = [[-35.95, -67.45], [-31.85, -64.85]];

export function valueOf(g: PublicGauge, m: Metric): number | null {
  if (m === "day") return g.day_status === "MISSING" || g.day_mm === null ? null : Number(g.day_mm);
  const p = g[m]; return p.total_mm === null ? null : Number(p.total_mm);
}
function klass(v: number | null, m: Metric) {
  if (v === null) return -1;
  let i = 0; while (i < BREAKS[m].length && v >= BREAKS[m][i]) i++; return i;
}

export default function MapPage() {
  const [list, setList] = useState<PublicGauge[] | null>(null);
  const [sum, setSum] = useState<NetworkSummary | null>(null);
  const [metric, setMetric] = useState<Metric>("d7");
  const [sel, setSel] = useState<PublicGauge | null>(null);
  const [err, setErr] = useState("");
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map>();
  const layer = useRef<L.LayerGroup>();
  const today = todayAR();

  useEffect(() => {
    publicApi.gauges().then(setList).catch((e) => { setList([]); setErr(isNetworkError(e) ? "El mapa necesita conexión." : e.message); });
  }, []);
  useEffect(() => {
    const days = METRICS.find((x) => x.id === metric)!.days;
    publicApi.summary(addDays(today, -(days - 1)), today).then(setSum).catch(() => setSum(null));
  }, [metric]);

  useEffect(() => {
    if (!el.current || map.current) return;
    const m = L.map(el.current, { zoomSnap: 0.5 }).fitBounds(SL_BOUNDS);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 16, attribution: "© OpenStreetMap" }).addTo(m);
    layer.current = L.layerGroup().addTo(m); map.current = m;
    return () => { m.remove(); map.current = undefined; };
  }, []);

  useEffect(() => {
    if (!layer.current || !list) return;
    layer.current.clearLayers();
    for (const g of list) {
      const v = valueOf(g, metric); const c = klass(v, metric);
      const label = v === null ? "s/d" : fmtMM(v);
      const icon = L.divIcon({ className: "", html: `<div class="mk r${c}${sel?.id === g.id ? " sel" : ""}">${label}</div>`,
        iconSize: [46, 26], iconAnchor: [23, 13] });
      L.marker([g.lat, g.lon], { icon, title: `${g.establishment_name} · ${g.name}`, keyboard: true })
        .on("click", () => setSel(g)).addTo(layer.current);
    }
  }, [list, metric, sel?.id]);

  const ranked = useMemo(() => [...(list ?? [])].sort((a, b) => (valueOf(b, metric) ?? -1) - (valueOf(a, metric) ?? -1)), [list, metric]);
  const label = METRICS.find((x) => x.id === metric)!.label.toLowerCase();

  function pick(g: PublicGauge) { setSel(g); map.current?.setView([g.lat, g.lon], 11); window.scrollTo({ top: 0, behavior: "smooth" }); }

  return (
    <main className="wrap">
      <h1>Mapa de lluvias</h1>
      <p className="mut">Aportes de productores de San Luis. Mediciones de pluviómetros, ubicación aproximada (±2 km).</p>
      <div className="chips" role="group" aria-label="Período del mapa">
        {METRICS.map((m) => <button key={m.id} className={"chip" + (metric === m.id ? " on" : "")} aria-pressed={metric === m.id}
          onClick={() => setMetric(m.id)}>{m.label}</button>)}
      </div>
      <div ref={el} className="map bigmap" aria-label="Mapa de pluviómetros" />
      <ShareButtons kind="mapa" compact />
      <div className="legend">
        <span className="sw r-1">s/d</span>sin medición <span className="sw r0">0</span>0 mm
        {BREAKS[metric].slice(1).map((b, i) => <span key={b}><span className={`sw r${i + 1}`} />{i === 0 ? `<${b}` : `${BREAKS[metric][i]}–${b}`}</span>)}
        <span><span className="sw r5" />≥{BREAKS[metric][4]} mm</span>
      </div>
      {err && <p className="warn">{err}</p>}

      {sel && <Ficha g={sel} onClose={() => setSel(null)} />}

      {sum && (
        <section className="card netsum">
          <h2>Red · {label}</h2>
          {sum.stations_with_data ? <>
            <p><b>{sum.stations_with_data}</b> de {sum.stations_public} pluviómetros con medición</p>
            <div className="mini">
              <div><b>{fmtMM(sum.median)}</b><span>mediana (mm)</span></div>
              <div><b>{fmtMM(sum.mean)}</b><span>promedio (mm)</span></div>
              <div><b>{fmtMM(sum.min)} – {fmtMM(sum.max)}</b><span>mínimo – máximo (mm)</span></div>
            </div>
            <p className="mut">Resume lo medido en cada pluviómetro. No es la lluvia total de la provincia.</p>
          </> : <p className="mut">Todavía no hay mediciones en este período.</p>}
        </section>)}

      <h2>Aportes · {label}</h2>
      {list === null ? <p className="mut">Cargando…</p> : !list.length ? <p className="mut">Todavía no hay pluviómetros compartidos.</p> : (
        <table className="hist aportes"><thead><tr><th>Establecimiento</th><th className="n">mm</th><th>Última lectura</th></tr></thead>
          <tbody>{ranked.map((g) => {
            const v = valueOf(g, metric);
            const cov = metric === "day" ? "" : ` · ${g[metric].days_with_data}/${g[metric].days_in_period} d`;
            return (
              <tr key={g.id} onClick={() => pick(g)} className={(v === null ? "missing " : "") + (sel?.id === g.id ? "selrow" : "")}>
                <td><button className="link rowlink" onClick={() => pick(g)}>{g.establishment_name}</button><div className="mut">{g.name}{cov}</div></td>
                <td className="n"><b>{v === null ? "—" : fmtMM(v)}</b></td>
                <td>{g.last_observation_date ? `${shortDate(g.last_observation_date)} · ${fmtMM(g.last_rainfall_mm)} mm` : "sin lecturas"}</td>
              </tr>);
          })}</tbody></table>)}
      <p className="mut">"—" = sin medición en el período: no significa que no llovió.</p>
    </main>
  );
}

function Ficha({ g, onClose }: { g: PublicGauge; onClose: () => void }) {
  const [days, setDays] = useState<Day[]>([]);
  const t = todayAR();
  useEffect(() => { publicApi.daily(g.id, addDays(t, -29), t).then(setDays).catch(() => setDays([])); }, [g.id]);
  const max = Math.max(1, ...days.map((d) => Number(d.rainfall_mm ?? 0)));
  return (
    <section className="card ficha" aria-label={`Ficha de ${g.establishment_name}`}>
      <div className="row between"><div><h2>{g.establishment_name}</h2><p className="mut">{g.name} · ubicación aproximada</p></div>
        <button className="sec" onClick={onClose} aria-label="Cerrar ficha">✕</button></div>
      <div className="mini">
        <div><b>{g.day_status === "MISSING" ? "—" : fmtMM(g.day_mm)}</b><span>hoy (mm)</span></div>
        <div><b>{g.d7.total_mm === null ? "—" : fmtMM(g.d7.total_mm)}</b><span>7 días · {g.d7.days_with_data}/7 con dato</span></div>
        <div><b>{g.d30.total_mm === null ? "—" : fmtMM(g.d30.total_mm)}</b><span>30 días · {g.d30.days_with_data}/30 con dato</span></div>
      </div>
      <div className="spark" aria-label="Lluvia diaria de los últimos 30 días">
        {days.map((d) => <i key={d.date} title={`${d.date}: ${d.status === "MISSING" ? "sin medición" : fmtMM(d.rainfall_mm) + " mm"}`}
          className={d.status === "MISSING" ? "m" : ""} style={{ height: d.status === "MISSING" ? "100%" : `${Math.max(2, (Number(d.rainfall_mm) / max) * 100)}%` }} />)}
      </div>
      <p className="mut">Últimos 30 días · barras rayadas = sin medición</p>
    </section>
  );
}
