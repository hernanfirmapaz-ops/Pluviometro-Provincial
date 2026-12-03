import L from "leaflet";
import "leaflet.markercluster";
import "leaflet.markercluster/dist/MarkerCluster.css";
import "leaflet/dist/leaflet.css";
import { useEffect, useMemo, useRef, useState } from "react";
import { ShareButtons } from "../components/Share";
import { MapLoading, Spinner } from "../components/Loading";
import { intensityLabel, kindOf } from "../lib/events";
import {
  addDays, Day, DepartmentSummary, fmtMM, isNetworkError, NetworkSummary, PublicGauge, publicApi, RemDay, RemStation, RemStations,
  Territory, todayAR,
  PublicEvent,
} from "../lib/api";
import { shortDate } from "../lib/period";
import { dayLabel, dayText, instrumentLabel } from "../lib/reading";

type Metric = "day" | "yday" | "d7" | "d30";
type Mode = "pluvios" | "deptos" | "rem";
type RemSort = "mm" | "depto" | "nombre";
const METRICS: { id: Metric; label: string; days: number }[] = [
  { id: "day", label: "Hoy", days: 1 }, { id: "yday", label: "Ayer", days: 1 }, { id: "d7", label: "7 días", days: 7 }, { id: "d30", label: "30 días", days: 30 },
];
// Cortes de la escala secuencial por métrica (mm). Clase 0 = 0 mm medido; -1 = sin dato.
const BREAKS: Record<Metric, number[]> = { day: [0.1, 5, 15, 30, 60], yday: [0.1, 5, 15, 30, 60], d7: [0.1, 10, 30, 60, 120], d30: [0.1, 25, 60, 120, 200] };
const FILL = ["#eef3f8", "#d6e6f7", "#a9cbef", "#5f9de0", "#2a6cc0", "#0f3f86"];
const SL_BOUNDS: L.LatLngBoundsExpression = [[-35.95, -67.45], [-31.85, -64.85]];

/** Texto del aporte: mm (con "≥" si rebalsó, "inap." si llovió <1 mm) o reporte sin medición. Clase extra para el marcador. */
export function aporte(g: PublicGauge, m: Metric): { text: string; extra: string } {
  const v = valueOf(g, m);
  if (m === "day" || m === "yday") {
    const st = m === "day" ? g.day_status : g.yday_status, q = m === "day" ? g.day_qualifier : g.yday_qualifier;
    if (st === "REPORTED_RAIN") return { text: "llovió", extra: " rep" };
    if (st === "REPORTED_DRY") return { text: "no", extra: " rep no" };
    if (q === "TRACE") return { text: "inap.", extra: "" };
    if (v !== null && q === "OVERFLOW") return { text: "≥" + fmtMM(v), extra: "" };
  } else {
    const p = g[m];
    if (v === null && (p.days_reported_rain ?? 0) > 0) return { text: `${p.days_reported_rain} d`, extra: " rep" };
    if (v !== null && p.at_least) return { text: "≥" + fmtMM(v), extra: "" };
  }
  return { text: v === null ? "s/d" : fmtMM(v), extra: "" };
}
export function valueOf(g: PublicGauge, m: Metric): number | null {
  if (m === "day") return g.day_status === "MISSING" || g.day_mm === null ? null : Number(g.day_mm);
  if (m === "yday") return g.yday_status === "MISSING" || g.yday_mm === null ? null : Number(g.yday_mm);
  const p = g[m]; return p.total_mm === null ? null : Number(p.total_mm);
}
export function remValue(s: RemStation, m: Metric): number | null {
  const v = m === "day" || m === "yday" ? s.day_mm : s.period_mm; return v === null ? null : Number(v);
}
export function klass(v: number | null, m: Metric) {
  if (v === null) return -1;
  let i = 0; while (i < BREAKS[m].length && v >= BREAKS[m][i]) i++; return i;
}
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));

export default function MapPage() {
  const [list, setList] = useState<PublicGauge[] | null>(null);
  const [events, setEvents] = useState<PublicEvent[]>([]);
  const evLayer = useRef<L.LayerGroup>();
  const [sum, setSum] = useState<NetworkSummary | null>(null);
  const [terr, setTerr] = useState<Territory[]>([]);
  const [attrib, setAttrib] = useState("");
  const [deps, setDeps] = useState<DepartmentSummary[]>([]);
  const [metric, setMetric] = useState<Metric>("d7");
  const [mode, setMode] = useState<Mode>("pluvios");
  const [sel, setSel] = useState<PublicGauge | null>(null);
  const [selDep, setSelDep] = useState<string | null>(null);
  const [err, setErr] = useState("");
  const [rem, setRem] = useState<RemStations | null>(null);
  const [selRem, setSelRem] = useState<RemStation | null>(null);
  const [remSort, setRemSort] = useState<RemSort>("mm");
  const remLayer = useRef<L.LayerGroup>();
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map>();
  const markers = useRef<L.MarkerClusterGroup>();
  const borders = useRef<L.GeoJSON>();
  const choro = useRef<L.GeoJSON>();
  const labels = useRef<L.LayerGroup>();
  const today = todayAR();
  const days = METRICS.find((x) => x.id === metric)!.days;
  const to = metric === "yday" ? addDays(today, -1) : today;   // "Ayer" (D60): un solo día, el de ayer
  const from = addDays(to, -(days - 1));

  useEffect(() => {
    publicApi.gauges().then(setList).catch((e) => { setList([]); setErr(isNetworkError(e) ? "El mapa necesita conexión." : e.message); });
    publicApi.territories().then((t) => { setTerr(t.territories); setAttrib(t.attribution); }).catch(() => {});
  }, []);
  useEffect(() => {
    publicApi.summary(from, to).then(setSum).catch(() => setSum(null));
    publicApi.departments(from, to).then((r) => setDeps(r.departments)).catch(() => setDeps([]));
    publicApi.events(Math.min(Math.max(days, 7), 30)).then(setEvents).catch(() => setEvents([]));
  }, [metric]);

  // Granizo, helada y viento (D54): íconos encima de todo, en la vista de pluviómetros (mínimo últimos 7 días)
  useEffect(() => {
    evLayer.current?.remove(); evLayer.current = undefined;
    if (!map.current || mode !== "pluvios" || !events.length) return;
    evLayer.current = L.layerGroup(events.map((e) => {
      const k = kindOf(e.kind);
      return L.marker([e.lat, e.lon], { zIndexOffset: 5000, keyboard: false, title: `${k.label} ${intensityLabel(e.intensity)} · ${shortDate(e.observation_date)}`,
        icon: L.divIcon({ className: "", iconSize: [26, 26], iconAnchor: [13, 30], html: `<div class="evmk">${k.icon}</div>` }) })
        .bindPopup(`<b>${k.icon} ${k.label} ${intensityLabel(e.intensity)}</b><br>${shortDate(e.observation_date)}${e.department_name ? ` · ${esc(e.department_name)}` : ""}<br><small>Ubicación aproximada (±2 km)</small>`);
    })).addTo(map.current);
  }, [mode, events]);
  useEffect(() => {
    if (mode !== "rem") return;
    publicApi.rem(days, metric === "yday" ? to : undefined).then(setRem).catch((e) => setErr(isNetworkError(e) ? "La red REM necesita conexión." : e.message));
  }, [mode, days, metric]);

  // Estaciones oficiales REM: cuadrados (se distinguen de los pluviómetros de productores, que son redondeados)
  useEffect(() => {
    remLayer.current?.remove(); remLayer.current = undefined;
    if (!map.current || mode !== "rem" || !rem) return;
    remLayer.current = L.layerGroup(rem.stations.map((s) => {
      const v = remValue(s, metric); const c = klass(v, metric); const on = selRem?.external_id === s.external_id;
      // Sin dato: cuadradito sin texto (59 estaciones no entran rotuladas a escala provincial); con dato: valor, arriba.
      const icon = v === null && !on
        ? L.divIcon({ className: "", iconSize: [12, 12], iconAnchor: [6, 6], html: `<div class="mkdot"></div>` })
        : L.divIcon({ className: "", iconSize: [44, 24], iconAnchor: [22, 12],
          html: `<div class="mk sq r${c}${on ? " sel" : ""}">${v === null ? "s/d" : fmtMM(v)}</div>` });
      return L.marker([s.lat, s.lon], { icon, title: `REM ${s.name}${v === null ? " · sin dato" : ""}`, keyboard: true,
        zIndexOffset: on ? 2000 : v === null ? 0 : 1000 + Math.round(v) }).on("click", () => setSelRem(s));
    })).addTo(map.current);
    const short = "Datos: REM San Luis — ULP";
    map.current.attributionControl.addAttribution(short);
    const m = map.current;
    return () => { m.attributionControl.removeAttribution(short); };
  }, [mode, rem, metric, selRem?.external_id]);

  // Mapa base + capa de marcadores agrupados
  useEffect(() => {
    if (!el.current || map.current) return;
    const m = L.map(el.current, { zoomSnap: 0.5 }).fitBounds(SL_BOUNDS);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 16, attribution: "© OpenStreetMap" }).addTo(m);
    markers.current = L.markerClusterGroup({
      maxClusterRadius: 44, disableClusteringAtZoom: 11, showCoverageOnHover: false, spiderfyOnMaxZoom: true,
      iconCreateFunction: (c) => L.divIcon({ className: "", iconSize: [44, 44], iconAnchor: [22, 22],
        html: `<div class="cl"><b>${c.getChildCount()}</b><span>pluv.</span></div>` }),
    }).addTo(m);
    map.current = m;
    return () => { m.remove(); map.current = undefined; };
  }, []);

  // Límites de departamentos, siempre visibles (dan contexto aunque no haya pluviómetros)
  useEffect(() => {
    if (!map.current || !terr.length) return;
    borders.current?.remove();
    const fc: GeoJSON.FeatureCollection = { type: "FeatureCollection",
      features: terr.map((t) => ({ type: "Feature", properties: { id: t.id, name: t.name }, geometry: t.geometry })) };
    borders.current = L.geoJSON(fc, { interactive: false, style: { color: "#7b8794", weight: 1.2, fill: false, opacity: 0.8 } }).addTo(map.current);
    if (attrib) map.current.attributionControl.addAttribution(esc(attrib));
  }, [terr]);

  // Vista por departamento: color según la mediana de los pluviómetros con dato
  useEffect(() => {
    choro.current?.remove(); choro.current = undefined; labels.current?.remove(); labels.current = undefined;
    if (!map.current || mode !== "deptos" || !terr.length) return;
    const byId = new Map(deps.map((d) => [d.id, d]));
    const fc: GeoJSON.FeatureCollection = { type: "FeatureCollection",
      features: terr.map((t) => ({ type: "Feature", properties: { id: t.id }, geometry: t.geometry })) };
    choro.current = L.geoJSON(fc, {
      style: (f) => {
        const d = byId.get(f!.properties.id); const c = klass(d?.median ?? null, metric);
        const on = selDep === f!.properties.id;
        return c === -1
          ? { color: on ? "#e07b00" : "#7b8794", weight: on ? 3 : 1.2, fillColor: "#c9d1d9", fillOpacity: 0.35, dashArray: "4 4" }
          : { color: on ? "#e07b00" : "#ffffff", weight: on ? 3 : 1.5, fillColor: FILL[c], fillOpacity: 0.85 };
      },
      onEachFeature: (f, layer) => { layer.on("click", () => setSelDep(f.properties.id)); },
    }).addTo(map.current);
    // Etiquetas dentro de cada departamento: nombre corto + mediana
    labels.current = L.layerGroup(terr.map((t) => {
      const d = byId.get(t.id); const txt = d && d.median !== null ? `${fmtMM(d.median)} mm` : "s/d";
      return L.marker([t.label_lat, t.label_lon], { interactive: true, keyboard: false, icon: L.divIcon({ className: "deplbl-wrap", iconSize: [140, 34], iconAnchor: [70, 17],
        html: `<div class="deplbl"><span>${esc(t.short_name)}</span><b>${txt}</b></div>` }) }).on("click", () => setSelDep(t.id));
    })).addTo(map.current);
  }, [mode, deps, terr, metric, selDep]);

  // Marcadores de pluviómetros (ocultos en la vista por departamento)
  useEffect(() => {
    const mc = markers.current; if (!mc || !list || !map.current) return;
    mc.clearLayers();
    if (mode !== "pluvios") { map.current.removeLayer(mc); return; }
    if (!map.current.hasLayer(mc)) mc.addTo(map.current);
    mc.addLayers(list.map((g) => {
      const v = valueOf(g, metric); const c = klass(v, metric); const a = aporte(g, metric);
      const icon = L.divIcon({ className: "", iconSize: [46, 26], iconAnchor: [23, 13],
        html: `<div class="mk r${c}${a.extra}${sel?.id === g.id ? " sel" : ""}">${a.text}</div>` });
      return L.marker([g.lat, g.lon], { icon, title: `${g.establishment_name} · ${g.name}`, keyboard: true }).on("click", () => setSel(g));
    }));
  }, [list, metric, sel?.id, mode]);

  const ranked = useMemo(() => [...(list ?? [])].sort((a, b) => (valueOf(b, metric) ?? -1) - (valueOf(a, metric) ?? -1)), [list, metric]);
  const depsRanked = useMemo(() => [...deps].sort((a, b) => (b.median ?? -1) - (a.median ?? -1)), [deps]);
  const label = METRICS.find((x) => x.id === metric)!.label.toLowerCase();
  const dep = deps.find((d) => d.id === selDep);
  const remRanked = useMemo(() => [...(rem?.stations ?? [])].sort((a, b) =>
    remSort === "nombre" ? a.name.localeCompare(b.name, "es")
      : remSort === "depto" ? (a.department_name ?? "").localeCompare(b.department_name ?? "", "es") || a.name.localeCompare(b.name, "es")
        : (remValue(b, metric) ?? -1) - (remValue(a, metric) ?? -1)), [rem, remSort, metric]);
  const remWith = rem?.stations.filter((s) => remValue(s, metric) !== null).length ?? 0;
  function pickRem(s: RemStation) { setSelRem(s); map.current?.setView([s.lat, s.lon], 10); window.scrollTo({ top: 0, behavior: "smooth" }); }

  function pick(g: PublicGauge) { setMode("pluvios"); setSel(g); map.current?.setView([g.lat, g.lon], 11); window.scrollTo({ top: 0, behavior: "smooth" }); }
  function pickDep(id: string) {
    setSelDep(id); const t = terr.find((x) => x.id === id);
    if (t && map.current) map.current.fitBounds(L.geoJSON(t.geometry).getBounds(), { padding: [20, 20] });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <main className="wrap">
      <h1>Mapa de lluvias</h1>
      <p className="mut">{mode === "rem"
        ? "Estaciones oficiales de la Red de Estaciones Meteorológicas (REM) de San Luis, ubicación exacta."
        : "Aportes de productores de San Luis: mediciones (pluviómetro, lata o balde) y avisos de lluvia sin medir. Ubicación aproximada (±2 km)."}</p>
      <div className="row between">
        <div className="chips" role="group" aria-label="Período del mapa">
          {METRICS.map((m) => <button key={m.id} className={"chip" + (metric === m.id ? " on" : "")} aria-pressed={metric === m.id}
            onClick={() => setMetric(m.id)}>{m.label}</button>)}
        </div>
        <div className="seg" role="group" aria-label="Ver por">
          <button className={mode === "pluvios" ? "on" : ""} aria-pressed={mode === "pluvios"} onClick={() => { setMode("pluvios"); setSelDep(null); setSelRem(null); }}>Pluviómetros</button>
          <button className={mode === "deptos" ? "on" : ""} aria-pressed={mode === "deptos"} onClick={() => { setMode("deptos"); setSel(null); setSelRem(null); }}>Departamentos</button>
          <button className={mode === "rem" ? "on" : ""} aria-pressed={mode === "rem"} onClick={() => { setMode("rem"); setSel(null); setSelDep(null); }}>Red REM</button>
        </div>
      </div>
      <div className="mapwrap">
        <div ref={el} className="map bigmap" aria-label="Mapa de pluviómetros" />
        <MapLoading />
      </div>
      <div className="legend">
        <span className="sw r-1">s/d</span>sin medición <span className="sw r0">0</span>0 mm
        {BREAKS[metric].slice(1).map((b, i) => <span key={b}><span className={`sw r${i + 1}`} />{i === 0 ? `<${b}` : `${BREAKS[metric][i]}–${b}`}</span>)}
        <span><span className="sw r5" />≥{BREAKS[metric][4]} mm</span>
        {mode === "deptos" && <span>· color = mediana de los pluviómetros del departamento</span>}
        {mode === "rem" && <span><span className="mkdot inl" /> estación REM sin dato · cuadrados = estaciones oficiales</span>}
        {mode === "pluvios" && events.length > 0 && <span>· 🧊 granizo ❄️ helada 💨 viento fuerte ({events.length} en los últimos {Math.min(Math.max(days, 7), 30)} días)</span>}
      </div>
      <ShareButtons kind="mapa" compact />
      {err && <p className="warn">{err}</p>}

      {mode === "pluvios" && sel && <Ficha g={sel} onClose={() => setSel(null)} />}
      {mode === "deptos" && dep && (
        <section className="card ficha" aria-label={`Departamento ${dep.name}`}>
          <div className="row between"><div><h2>{dep.name}</h2><p className="mut">Departamento · {label}</p></div>
            <button className="sec" onClick={() => setSelDep(null)} aria-label="Cerrar">✕</button></div>
          {dep.stations_with_data ? <div className="mini">
            <div><b>{fmtMM(dep.median)}</b><span>mediana (mm)</span></div>
            <div><b>{fmtMM(dep.min)} – {fmtMM(dep.max)}</b><span>mínimo – máximo (mm)</span></div>
            <div><b>{dep.stations_with_data}/{dep.stations_public}</b><span>pluviómetros con medición</span></div>
          </div> : <p className="mut">{dep.stations_public ? "Ningún pluviómetro del departamento midió en este período." : "Todavía no hay pluviómetros compartidos en este departamento."}</p>}
          <p className="mut">Resume lo medido en cada pluviómetro. No es la lluvia total caída en el departamento.</p>
        </section>)}

      {mode === "rem" && selRem && <FichaRem s={selRem} onClose={() => setSelRem(null)} />}

      {mode !== "rem" && sum && (
        <section className="card netsum">
          <h2>Provincia · {label}</h2>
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

      {mode === "rem" ? <>
        <h2>Red REM · {label}</h2>
        <p className="mut">Red de Estaciones Meteorológicas de San Luis (Universidad de La Punta). {rem
          ? `${remWith} de ${rem.stations.length} estaciones con dato${rem.last_import_at ? ` · actualizado ${shortDate(rem.last_import_at.slice(0, 10))}` : ""}.` : ""}</p>
        <div className="chips" role="group" aria-label="Ordenar tabla REM">
          {(["mm", "depto", "nombre"] as RemSort[]).map((k) => <button key={k} className={"chip" + (remSort === k ? " on" : "")} aria-pressed={remSort === k}
            onClick={() => setRemSort(k)}>{k === "mm" ? "Por lluvia" : k === "depto" ? "Por departamento" : "A–Z"}</button>)}
        </div>
        {rem === null ? <Spinner text="Cargando estaciones REM…" /> : (
          <table className="hist aportes rem"><thead><tr><th>Estación</th><th className="n">mm</th><th>Último dato</th></tr></thead>
            <tbody>{remRanked.map((s) => {
              const v = remValue(s, metric);
              const cov = metric === "day" || metric === "yday" ? "" : ` · ${s.days_with_data}/${s.days_in_period} d`;
              return (
                <tr key={s.external_id} onClick={() => pickRem(s)} className={(v === null ? "missing " : "") + (selRem?.external_id === s.external_id ? "selrow" : "")}>
                  <td><button className="link rowlink" onClick={() => pickRem(s)}>{s.name}</button>
                    <div className="mut">N.º {s.external_id} · {s.department_name ?? "—"}{cov}{s.mean_annual_mm ? ` · media ${s.mean_annual_mm} mm/año` : ""}</div></td>
                  <td className="n"><b>{v === null ? "—" : fmtMM(v)}</b>{v !== null && s.isolated_days > 0 && <span className="qf x" title="Dato dudoso: un día de 100 mm o más que ninguna estación vecina acompañó"> ⚠</span>}{v !== null && s.partial_days > 0 && <span className="qf p" title="Incluye días con registro incompleto: el total puede quedar corto"> *</span>}</td>
                  <td>{s.last_data_date ? shortDate(s.last_data_date) : "sin datos cargados"}</td>
                </tr>);
            })}</tbody></table>)}
        <dl className="leyenda" aria-label="Referencias de la tabla">
          <div><dt>—</dt><dd>Sin dato de la estación en el período. No quiere decir que no llovió.</dd></div>
          <div><dt className="qf p">*</dt><dd>Algún día con registro incompleto: el total puede quedar corto.</dd></div>
          <div><dt className="qf x">⚠</dt><dd>Dato dudoso: un día de 100 mm o más que ninguna estación vecina (hasta 60 km) acompañó.</dd></div>
        </dl>
        {rem && <p className="attr">{rem.attribution}</p>}
      </> : mode === "deptos" ? <>
        <h2>Por departamento · {label}</h2>
        <table className="hist aportes"><thead><tr><th>Departamento</th><th className="n">Mediana</th><th className="n">Con dato</th></tr></thead>
          <tbody>{depsRanked.map((d) => (
            <tr key={d.id} onClick={() => pickDep(d.id)} className={(d.median === null ? "missing " : "") + (selDep === d.id ? "selrow" : "")}>
              <td><button className="link rowlink" onClick={() => pickDep(d.id)}>{d.name}</button></td>
              <td className="n"><b>{d.median === null ? "—" : fmtMM(d.median) + " mm"}</b></td>
              <td className="n">{d.stations_with_data}/{d.stations_public}</td>
            </tr>))}</tbody></table>
        <p className="mut">"—" = ningún pluviómetro compartido midió en el período.</p>
      </> : <>
        <h2>Aportes · {label}</h2>
        {list === null ? <Spinner text="Cargando pluviómetros…" /> : !list.length ? <p className="mut">Todavía no hay pluviómetros compartidos.</p> : (
          <table className="hist aportes"><thead><tr><th>Establecimiento</th><th className="n">mm</th><th>Última lectura</th></tr></thead>
            <tbody>{ranked.map((g) => {
              const v = valueOf(g, metric);
              const cov = metric === "day" || metric === "yday" ? "" : ` · ${g[metric].days_with_data}/${g[metric].days_in_period} d`;
              return (
                <tr key={g.id} onClick={() => pick(g)} className={(v === null ? "missing " : "") + (sel?.id === g.id ? "selrow" : "")}>
                  <td><button className="link rowlink" onClick={() => pick(g)}>{g.establishment_name}</button>
                    <div className="mut">{g.name}{g.department_name ? ` · ${g.department_name}` : ""}{cov}</div></td>
                  <td className="n"><b>{(() => { const a = aporte(g, metric); return a.text === "s/d" ? "—" : a.text; })()}</b></td>
                  <td>{g.last_observation_date ? `${shortDate(g.last_observation_date)} · ${fmtMM(g.last_rainfall_mm)} mm` : "sin lecturas"}</td>
                </tr>);
            })}</tbody></table>)}
        <p className="mut">"—" = sin medición en el período: no significa que no llovió. "llovió" / "3 d" = aviso de lluvia sin
          medir (no suma mm). "≥" = el recipiente rebalsó. "inap." = llovió menos de 1 mm.</p>
      </>}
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
      <div className="row between"><div><h2>{g.establishment_name}</h2>
        <p className="mut">{g.name}{g.department_name ? ` · Depto. ${g.department_name}` : ""} · {instrumentLabel(g.instrument)} · ubicación aproximada</p></div>
        <button className="sec" onClick={onClose} aria-label="Cerrar ficha">✕</button></div>
      <div className="mini">
        <div><b>{(() => { const a = aporte(g, "day"); return a.text === "s/d" ? "—" : a.text; })()}</b><span>hoy{g.instrument === "NONE" ? "" : " (mm)"}</span></div>
        <div><b>{(() => { const a = aporte(g, "yday"); return a.text === "s/d" ? "—" : a.text; })()}</b><span>ayer{g.instrument === "NONE" ? "" : " (mm)"}</span></div>
        <div><b>{g.d7.total_mm === null ? "—" : fmtMM(g.d7.total_mm)}</b><span>7 días · {g.d7.days_with_data}/7 con dato</span></div>
        <div><b>{g.d30.total_mm === null ? "—" : fmtMM(g.d30.total_mm)}</b><span>30 días · {g.d30.days_with_data}/30 con dato</span></div>
      </div>
      <div className="spark" aria-label="Lluvia diaria de los últimos 30 días">
        {days.map((d) => <i key={d.date} title={`${d.date}: ${dayLabel(d)}${d.rainfall_mm !== null ? " · " + dayText(d) + " mm" : ""}`}
          className={d.status === "MISSING" ? "m" : d.status.startsWith("REPORTED") ? "rp" : ""}
          style={{ height: d.status === "MISSING" ? "100%" : d.status === "REPORTED_RAIN" ? "30%" : d.status === "REPORTED_DRY" ? "2px" : `${Math.max(2, (Number(d.rainfall_mm) / max) * 100)}%` }} />)}
      </div>
      <p className="mut">Últimos 30 días · barras rayadas = sin medición</p>
    </section>
  );
}

function FichaRem({ s, onClose }: { s: RemStation; onClose: () => void }) {
  const [days, setDays] = useState<RemDay[]>([]);
  const t = todayAR();
  useEffect(() => { publicApi.remDaily(s.external_id, addDays(t, -29), t).then(setDays).catch(() => setDays([])); }, [s.external_id]);
  const max = Math.max(1, ...days.map((d) => Number(d.rainfall_mm ?? 0)));
  const with30 = days.filter((d) => d.status !== "MISSING");
  const tot30 = with30.reduce((a, d) => a + Number(d.rainfall_mm), 0);
  const nPart = days.filter((d) => d.quality_flag === "PARCIAL").length;
  const nIso = days.filter((d) => d.quality_flag === "AISLADO").length;
  const tip = (d: RemDay) => `${d.date}: ${d.status === "MISSING" ? "sin dato" : fmtMM(d.rainfall_mm) + " mm"}` +
    (d.quality_flag === "PARCIAL" ? ` · registro incompleto (${d.coverage_hours} h)` : d.quality_flag === "AISLADO" ? " · sin respaldo de vecinas" : "");
  return (
    <section className="card ficha" aria-label={`Estación REM ${s.name}`}>
      <div className="row between nowrap"><div><h2>{s.name}</h2>
        <p className="mut">Estación REM N.º {s.external_id}{s.department_name ? ` · Depto. ${s.department_name}` : ""}
          {s.elevation_m ? ` · ${s.elevation_m} m` : ""} · ubicación exacta</p></div>
        <button className="sec" onClick={onClose} aria-label="Cerrar ficha">✕</button></div>
      <div className="mini">
        <div><b>{with30.length ? fmtMM(tot30) : "—"}</b><span>30 días · {with30.length}/30 con dato</span></div>
        <div><b>{s.last_data_date ? shortDate(s.last_data_date) : "—"}</b><span>último dato</span></div>
        <div><b>{s.mean_annual_mm ?? "—"}</b><span>media anual (mm){s.full_years ? ` · ${s.full_years} años` : ""}</span></div>
        <div><b>{s.portal_series_from ? s.portal_series_from.slice(0, 4) : "—"}</b><span>datos desde</span></div>
      </div>
      <div className="spark" aria-label="Lluvia diaria de los últimos 30 días">
        {days.map((d) => <i key={d.date} title={tip(d)}
          className={d.status === "MISSING" ? "m" : d.quality_flag === "PARCIAL" ? "p" : d.quality_flag === "AISLADO" ? "x" : ""}
          style={{ height: d.status === "MISSING" ? "100%" : `${Math.max(2, (Number(d.rainfall_mm) / max) * 100)}%` }} />)}
      </div>
      <p className="mut">Últimos 30 días · rayado = sin dato{nPart ? ` · claro = registro incompleto (${nPart})` : ""}
        {nIso ? ` · naranja = sin respaldo de vecinas (${nIso})` : ""}</p>
      {s.mean_annual_mm === null && s.full_years !== null && s.full_years > 0 && <p className="mut">Sin media anual: la serie tiene valores imposibles.</p>}
      <p className="attr">Datos: Red de Estaciones Meteorológicas (REM) de San Luis — Universidad de La Punta</p>
    </section>
  );
}
