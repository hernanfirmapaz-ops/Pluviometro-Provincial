import { instrumentLabel, INSTRUMENTS } from "../lib/reading";
import { Spinner } from "../components/Loading";
import { byClient, hasClients } from "../lib/clients";
import { FormEvent, useEffect, useState } from "react";
import MapPicker, { Pos } from "../components/MapPicker";
import { api, Gauge, isNetworkError } from "../lib/api";

const STATUS: Record<string, string> = { ACTIVE: "Activo", INACTIVE: "Inactivo", MAINTENANCE: "En mantenimiento", RETIRED: "Retirado" };
const SRC: Record<string, string> = { GPS: "GPS", MAP: "marcado en mapa", MANUAL: "manual" };

export default function Gauges({ online, onNew }: { online: boolean; onNew: () => void }) {
  const [list, setList] = useState<Gauge[] | null>(null);
  const [editing, setEditing] = useState<Gauge | null>(null);
  const [filter, setFilter] = useState<string>("");
  const load = () => api.gauges().then(({ list }) => setList(list)).catch(() => setList([]));
  async function setClient(g: Gauge) {
    const v = window.prompt?.(`Productor / cliente de "${g.establishment_name}" (vale para todos sus puntos). Dejalo vacío para quitarlo:`, g.client_name ?? "");
    if (v === null || v === undefined) return;
    try { await api.updateEstablishment(g.establishment_id, g.establishment_name, v.trim() || null); load(); }
    catch (err) { alert(isNetworkError(err) ? "Necesita conexión." : err instanceof Error ? err.message : "Error."); }
  }
  useEffect(() => { load(); }, []);

  if (editing) return <EditGauge g={editing} onDone={() => { setEditing(null); load(); }} />;
  return (
    <main className="wrap">
      <div className="row between"><h1>Pluviómetros</h1>
        <button onClick={onNew} disabled={!online}>+ Agregar</button></div>
      {!online && <p className="warn">Sin conexión: podés ver la lista, pero agregar o editar necesita señal.</p>}
      {list && hasClients(list) && (
        <div className="chips" role="group" aria-label="Filtrar por cliente">
          <button className={"chip" + (filter === "" ? " on" : "")} aria-pressed={filter === ""} onClick={() => setFilter("")}>Todos</button>
          {byClient(list).map((grp) => <button key={grp.client} className={"chip" + (filter === grp.client ? " on" : "")}
            aria-pressed={filter === grp.client} onClick={() => setFilter(grp.client)}>{grp.client} ({grp.gauges.length})</button>)}
        </div>)}
      {list === null ? <Spinner /> : !list.length ? <p>No tenés puntos de medición todavía.</p> : byClient(list)
        .filter((grp) => !filter || grp.client === filter).map((grp) => (
        <section key={grp.client} aria-label={grp.client}>
          {hasClients(list) && <h2 className="clienth">👤 {grp.client}</h2>}
        <div className="glist">
          {grp.gauges.map((g) => (
            <article key={g.id} className="card gcard">
              <div className="row between">
                <div><h2>{g.name} <span className="mut">· {g.code}</span></h2>
                  <p className="mut">{g.establishment_name} · {instrumentLabel(g.instrument)}{g.instrument === "CONTAINER" ? ` (boca ${g.orifice_diameter_cm} cm)` : ""}</p></div>
                <div className="badges"><span className={"badge s-" + g.status}>{STATUS[g.status] ?? g.status}</span>
                  <span className={"badge " + (g.visibility === "PUBLIC_APPROX" ? "v-pub" : "")}>{g.visibility === "PUBLIC_APPROX" ? "En el mapa" : "Privado"}</span></div>
              </div>
              <p className="mut">{g.lat.toFixed(5)}, {g.lon.toFixed(5)} · {SRC[g.location_source] ?? g.location_source}
                {g.location_accuracy_m != null ? ` ±${g.location_accuracy_m} m` : ""}</p>
              {g.notes && <p>{g.notes}</p>}
              {g.warnings.map((w) => <p key={w} className="warn">⚠ {w}</p>)}
              <div className="row"><button className="sec" onClick={() => setEditing(g)} disabled={!online}>Editar o mover</button>
                <button className="link" disabled={!online} onClick={() => setClient(g)}>{g.client_name ? "Cambiar cliente" : "Asignar cliente"}</button></div>
            </article>))}
        </div></section>))}
    </main>
  );
}

function EditGauge({ g, onDone }: { g: Gauge; onDone: () => void }) {
  const [name, setName] = useState(g.name);
  const [code, setCode] = useState(g.code);
  const [status, setStatus] = useState(g.status);
  const [notes, setNotes] = useState(g.notes ?? "");
  const [share, setShare] = useState(g.visibility === "PUBLIC_APPROX");
  const [pos, setPos] = useState<Pos>({ lat: g.lat, lon: g.lon, src: g.location_source as Pos["src"] });
  const [moved, setMoved] = useState(false);
  const [instrument, setInstrument] = useState(g.instrument);
  const [diam, setDiam] = useState(g.orifice_diameter_cm ?? "");
  const [msg, setMsg] = useState("");

  async function save(e: FormEvent) {
    e.preventDefault(); setMsg("");
    const body: Record<string, unknown> = {};
    if (name !== g.name) body.name = name;
    if (code !== g.code) body.code = code;
    if (status !== g.status) body.status = status;
    if (notes !== (g.notes ?? "")) body.notes = notes || null;
    if (share !== (g.visibility === "PUBLIC_APPROX")) body.visibility = share ? "PUBLIC_APPROX" : "PRIVATE";
    if (instrument !== g.instrument) body.instrument = instrument;
    if (instrument === "CONTAINER" && String(diam) !== String(g.orifice_diameter_cm ?? "")) body.orifice_diameter_cm = Number(String(diam).replace(",", "."));
    if (moved) Object.assign(body, { lat: pos.lat, lon: pos.lon, location_source: pos.src,
      location_accuracy_m: pos.acc ? Math.round(pos.acc) : null });
    if (!Object.keys(body).length) { onDone(); return; }
    try { await api.patchGauge(g.id, body); onDone(); }
    catch (err) { setMsg(isNetworkError(err) ? "Editar necesita conexión." : err instanceof Error ? err.message : "Error."); }
  }

  return (
    <main className="wrap">
      <h1>Editar punto de medición</h1>
      <form className="card" onSubmit={save}>
        <label>Nombre<input value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} /></label>
        <label>Código<input value={code} onChange={(e) => setCode(e.target.value)} required maxLength={40} /></label>
        <label>Estado<select value={status} onChange={(e) => setStatus(e.target.value)}>
          {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label>Mide con<select value={instrument} onChange={(e) => setInstrument(e.target.value as Gauge["instrument"])}>
          {INSTRUMENTS.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select></label>
        {instrument === "CONTAINER" && <label>Ancho de la boca (cm)<input inputMode="decimal" value={diam} onChange={(e) => setDiam(e.target.value)} required /></label>}
        <label>Observaciones<input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Ej.: entre árboles, a 2 m del molino" /></label>
        <label className="check"><input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} />
          <span>Compartir en el mapa de lluvias de la red (establecimiento y ubicación aproximada ±2 km). Si lo desactivás, deja de verse en el mapa; tus datos no se borran.</span></label>
        <h2>Ubicación</h2>
        <MapPicker value={pos} onChange={(p) => { setPos(p); setMoved(true); }} />
        {moved && <p className="warn">La ubicación cambia desde ahora. Las mediciones anteriores no se modifican y el cambio queda registrado.</p>}
        {msg && <p className="err" role="alert">{msg}</p>}
        <div className="row"><button>Guardar cambios</button><button type="button" className="sec" onClick={onDone}>Cancelar</button></div>
      </form>
    </main>
  );
}
