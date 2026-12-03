import { FormEvent, useState } from "react";
import MapPicker, { Pos } from "../components/MapPicker";
import { api } from "../lib/api";
import { guest } from "../lib/guest";
import { instrumentLabel } from "../lib/reading";

/** Después de crear cuenta o ingresar: pasa las lecturas cargadas sin cuenta a un punto de medición. */
export default function GuestImport({ shareDefault, onDone }: { shareDefault: boolean; onDone: () => void }) {
  const g = guest.get();
  const [est, setEst] = useState("");
  const [name, setName] = useState("");
  const [pos, setPos] = useState<Pos | null>(g.pos ?? null);
  const [share, setShare] = useState(shareDefault);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!pos) { setMsg("Marcá dónde está el medidor con el GPS o tocando el mapa."); return; }
    setBusy(true); setMsg("");
    try {
      const ests = await api.establishments();
      const establishment_id = est ? (await api.createEstablishment(est)).id : ests[0]?.id ?? (await api.createEstablishment("Mi campo")).id;
      const gauge = await api.createGauge({ establishment_id, name, code: name.slice(0, 20).toUpperCase(), lat: pos.lat, lon: pos.lon,
        location_source: pos.src, instrument: g.instrument, ...(g.instrument === "CONTAINER" ? { orifice_diameter_cm: g.diameter_cm } : {}),
        visibility: share ? "PUBLIC_APPROX" : "PRIVATE", location_accuracy_m: pos.acc ? Math.round(pos.acc) : null });
      const fails: string[] = [];
      for (const r of [...g.readings].reverse()) {
        try {
          await api.createObservation({ gauge_id: gauge.id, observation_date: r.date, rainfall_mm: r.mm, client_operation_id: r.id,
            confirm_extreme: true, measurement_status: r.status, ...(r.qualifier ? { reading_qualifier: r.qualifier } : {}),
            comment: "Cargada sin cuenta" });
          guest.remove(r.id);
        } catch { fails.push(r.date); }
      }
      if (fails.length) { setMsg(`No se pudieron pasar ${fails.length} lectura(s) (${fails.join(", ")}). Quedan en el celular: probá de nuevo.`); setBusy(false); return; }
      guest.clear(); onDone();
    } catch (err) { setMsg(err instanceof Error ? err.message : "No se pudo conectar."); setBusy(false); }
  }

  return (
    <main className="wrap">
      <h1>Guardar tus {g.readings.length} lecturas</h1>
      <p className="mut">Las cargaste sin cuenta en este celular ({instrumentLabel(g.instrument)}). {g.pos ? "Revisá la ubicación y ponele un nombre al punto: pasan a tu historial." : "Decinos dónde está el medidor y pasan a tu historial."}</p>
      <form className="card" onSubmit={submit}>
        <label>Establecimiento (opcional)<input value={est} onChange={(e) => setEst(e.target.value)} placeholder="Ej.: La Aguada" /></label>
        <label>Nombre del punto<input value={name} onChange={(e) => setName(e.target.value)} required placeholder="Ej.: Casco" /></label>
        <MapPicker value={pos} onChange={setPos} />
        <label className="check"><input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} />
          <span>Compartir en el mapa de lluvias (ubicación aproximada ±2 km)</span></label>
        {msg && <p className="err" role="alert">{msg}</p>}
        <div className="row"><button disabled={busy}>{busy ? "Guardando…" : "Guardar en mi cuenta"}</button>
          <button type="button" className="sec" disabled={busy} onClick={onDone}>Ahora no</button></div>
      </form>
    </main>
  );
}
