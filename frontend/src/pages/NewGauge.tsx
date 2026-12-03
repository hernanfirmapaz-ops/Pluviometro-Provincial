import { FormEvent, useEffect, useState } from "react";
import MapPicker, { Pos } from "../components/MapPicker";
import { api, Establishment } from "../lib/api";
import { Instrument, INSTRUMENTS } from "../lib/reading";

export default function NewGauge({ onDone, onCancel, shareDefault }: { onDone: () => void; onCancel: () => void; shareDefault: boolean }) {
  const [ests, setEsts] = useState<Establishment[]>([]);
  const [client, setClient] = useState("");
  const [estId, setEstId] = useState("");
  const [newEst, setNewEst] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [pos, setPos] = useState<Pos | null>(null);
  const [msg, setMsg] = useState("");
  const [share, setShare] = useState(shareDefault);
  const [instrument, setInstrument] = useState<Instrument>("RAIN_GAUGE");
  const [diam, setDiam] = useState("");

  useEffect(() => { api.establishments().then((e) => { setEsts(e); if (e[0]) setEstId(e[0].id); }).catch(() => {}); }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!pos) { setMsg("Marcá la ubicación con el GPS o tocando el mapa."); return; }
    const d = Number(diam.replace(",", "."));
    if (instrument === "CONTAINER" && !(d >= 3 && d <= 100)) { setMsg("Medí el ancho de la boca del recipiente (entre 3 y 100 cm)."); return; }
    try {
      let establishment_id = estId;
      if (!establishment_id || newEst) establishment_id = (await api.createEstablishment(newEst || "Mi campo", client.trim() || null)).id;
      await api.createGauge({ establishment_id, name, code: code || name.slice(0, 20).toUpperCase(),
        lat: pos.lat, lon: pos.lon, location_source: pos.src, instrument,
        ...(instrument === "CONTAINER" ? { orifice_diameter_cm: d } : {}), visibility: share ? "PUBLIC_APPROX" : "PRIVATE", location_accuracy_m: pos.acc ? Math.round(pos.acc) : null });
      onDone();
    } catch (err) { setMsg(err instanceof Error ? err.message : "Error al guardar."); }
  }

  return (
    <main className="wrap">
      <h1>Agregar punto de medición</h1>
      <form className="card" onSubmit={submit}>
        {ests.length > 0 && !newEst ? (
          <label>Establecimiento<select value={estId} onChange={(e) => setEstId(e.target.value)}>
            {ests.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
        ) : null}
        <label>{ests.length ? "…o crear establecimiento nuevo" : "Establecimiento"}
          <input value={newEst} onChange={(e) => setNewEst(e.target.value)} placeholder="Ej.: La Aguada" required={!ests.length} /></label>
        {(newEst || !ests.length) && (
          <label>Productor / cliente (opcional)
            <input value={client} onChange={(e) => setClient(e.target.value)} placeholder="Ej.: Juan Pérez" maxLength={160} />
            <small className="mut">Para agrónomos que cargan lluvia de varios productores: la app los agrupa por cliente.</small></label>)}
        <fieldset className="instr"><legend>¿Con qué medís la lluvia?</legend>
          {INSTRUMENTS.map((x) => (
            <label key={x.id} className={"opt" + (instrument === x.id ? " on" : "")}>
              <input type="radio" name="instrument" checked={instrument === x.id} onChange={() => setInstrument(x.id)} />
              <span><b>{x.label}</b><small>{x.help}</small></span></label>))}
        </fieldset>
        {instrument === "CONTAINER" && <label>Ancho de la boca del recipiente<span className="mmwrap">
          <input className="mm" inputMode="decimal" value={diam} onChange={(e) => setDiam(e.target.value)} placeholder="30" required /><b>cm</b></span></label>}
        {(instrument === "CAN" || instrument === "CONTAINER") && <Guide />}
        <label>Nombre del punto<input value={name} onChange={(e) => setName(e.target.value)} required placeholder="Ej.: Casco, Lote 12" /></label>
        <label>Código (opcional)<input value={code} onChange={(e) => setCode(e.target.value)} maxLength={40} /></label>
        <MapPicker value={pos} onChange={setPos} />
        <label className="check"><input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} />
          <span>Compartir en el mapa de lluvias de la red (establecimiento y ubicación aproximada ±2 km)</span></label>
        {msg && <p className="err" role="alert">{msg}</p>}
        <div className="row"><button>Guardar</button><button type="button" className="sec" onClick={onCancel}>Cancelar</button></div>
      </form>
    </main>
  );
}

/** Guía de una pantalla para medir con lo que haya en el campo. */
export function Guide() {
  return (
    <details className="guide" open>
      <summary>Cómo medir bien con una lata o un balde</summary>
      <ol>
        <li><b>Paredes rectas</b>: una lata de durazno sirve. Sin tapa, sin abolladuras en la boca, fondo plano.</li>
        <li><b>A cielo abierto</b>, lejos de árboles, techos y paredes, a ~1 m del suelo y bien firme (que no se vuelque).</li>
        <li><b>Leé siempre a la misma hora</b> (a la mañana) y vaciá el recipiente después de leer.</li>
        <li><b>Lata</b>: regla parada en el fondo, leé la altura del agua en mm. <b>Balde o botella</b>: volcá el agua en una
          jarra medidora y anotá los ml; la app calcula los mm.</li>
        <li>Si <b>rebalsó</b>, marcalo: queda como "al menos" ese valor. Si llovió muy poco y no se puede leer, usá
          <b> "Llovió menos de 1 mm"</b>.</li>
      </ol>
    </details>
  );
}
