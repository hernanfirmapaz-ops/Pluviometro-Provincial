import { FormEvent, useEffect, useState } from "react";
import MapPicker, { Pos } from "../components/MapPicker";
import { api, Establishment } from "../lib/api";

export default function NewGauge({ onDone, onCancel, shareDefault }: { onDone: () => void; onCancel: () => void; shareDefault: boolean }) {
  const [ests, setEsts] = useState<Establishment[]>([]);
  const [estId, setEstId] = useState("");
  const [newEst, setNewEst] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [pos, setPos] = useState<Pos | null>(null);
  const [msg, setMsg] = useState("");
  const [share, setShare] = useState(shareDefault);

  useEffect(() => { api.establishments().then((e) => { setEsts(e); if (e[0]) setEstId(e[0].id); }).catch(() => {}); }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!pos) { setMsg("Marcá la ubicación con el GPS o tocando el mapa."); return; }
    try {
      let establishment_id = estId;
      if (!establishment_id || newEst) establishment_id = (await api.createEstablishment(newEst || "Mi campo")).id;
      await api.createGauge({ establishment_id, name, code: code || name.slice(0, 20).toUpperCase(),
        lat: pos.lat, lon: pos.lon, location_source: pos.src, visibility: share ? "PUBLIC_APPROX" : "PRIVATE", location_accuracy_m: pos.acc ? Math.round(pos.acc) : null });
      onDone();
    } catch (err) { setMsg(err instanceof Error ? err.message : "Error al guardar."); }
  }

  return (
    <main className="wrap">
      <h1>Agregar pluviómetro</h1>
      <form className="card" onSubmit={submit}>
        {ests.length > 0 && !newEst ? (
          <label>Establecimiento<select value={estId} onChange={(e) => setEstId(e.target.value)}>
            {ests.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
        ) : null}
        <label>{ests.length ? "…o crear establecimiento nuevo" : "Establecimiento"}
          <input value={newEst} onChange={(e) => setNewEst(e.target.value)} placeholder="Ej.: La Aguada" required={!ests.length} /></label>
        <label>Nombre del pluviómetro<input value={name} onChange={(e) => setName(e.target.value)} required placeholder="Ej.: Casco, Lote 12" /></label>
        <label>Código (opcional)<input value={code} onChange={(e) => setCode(e.target.value)} maxLength={40} /></label>
        <MapPicker value={pos} onChange={setPos} />
        <label className="check"><input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} />
          <span>Compartir en el mapa de lluvias de la red (establecimiento y ubicación aproximada ±2 km)</span></label>
        {msg && <p className="err" role="alert">{msg}</p>}
        <div className="row"><button>Guardar pluviómetro</button><button type="button" className="sec" onClick={onCancel}>Cancelar</button></div>
      </form>
    </main>
  );
}
