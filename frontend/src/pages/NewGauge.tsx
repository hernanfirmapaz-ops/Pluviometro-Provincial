import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { FormEvent, useEffect, useRef, useState } from "react";
import { api, Establishment } from "../lib/api";

const icon = L.divIcon({ className: "pin", html: "<span></span>", iconSize: [22, 22], iconAnchor: [11, 22] });

export default function NewGauge({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
  const [ests, setEsts] = useState<Establishment[]>([]);
  const [estId, setEstId] = useState("");
  const [newEst, setNewEst] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [pos, setPos] = useState<{ lat: number; lon: number; src: "GPS" | "MAP" | "MANUAL"; acc?: number } | null>(null);
  const [msg, setMsg] = useState("");
  const mapEl = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map>();
  const marker = useRef<L.Marker>();

  useEffect(() => { api.establishments().then((e) => { setEsts(e); if (e[0]) setEstId(e[0].id); }); }, []);

  useEffect(() => {
    if (!mapEl.current || map.current) return;
    const m = L.map(mapEl.current).setView([-33.68, -65.46], 8);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(m);
    m.on("click", (e: L.LeafletMouseEvent) => setPos({ lat: e.latlng.lat, lon: e.latlng.lng, src: "MAP" }));
    map.current = m;
    return () => { m.remove(); map.current = undefined; };
  }, []);

  useEffect(() => {
    if (!pos || !map.current) return;
    if (!marker.current) {
      marker.current = L.marker([pos.lat, pos.lon], { draggable: true, icon }).addTo(map.current);
      marker.current.on("dragend", () => { const p = marker.current!.getLatLng(); setPos({ lat: p.lat, lon: p.lng, src: "MAP" }); });
    } else marker.current.setLatLng([pos.lat, pos.lon]);
  }, [pos]);

  function gps() {
    if (!navigator.geolocation) { setMsg("Este navegador no tiene GPS. Tocá el mapa."); return; }
    setMsg("Buscando GPS…");
    navigator.geolocation.getCurrentPosition(
      (p) => { setPos({ lat: p.coords.latitude, lon: p.coords.longitude, src: "GPS", acc: p.coords.accuracy });
        map.current?.setView([p.coords.latitude, p.coords.longitude], 15); setMsg(`GPS ±${Math.round(p.coords.accuracy)} m. Podés mover el pin.`); },
      () => setMsg("No se pudo usar el GPS. Tocá el mapa para marcar el punto."),
      { enableHighAccuracy: true, timeout: 10000 });
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!pos) { setMsg("Marcá la ubicación con el GPS o tocando el mapa."); return; }
    try {
      let establishment_id = estId;
      if (!establishment_id || newEst) establishment_id = (await api.createEstablishment(newEst || "Mi campo")).id;
      await api.createGauge({ establishment_id, name, code: code || name.slice(0, 20).toUpperCase(),
        lat: pos.lat, lon: pos.lon, location_source: pos.src, location_accuracy_m: pos.acc ? Math.round(pos.acc) : null });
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
        <div className="row"><button type="button" className="sec" onClick={gps}>Usar mi ubicación</button>
          <span className="mut">{msg || "O tocá el mapa para poner el pin."}</span></div>
        <div ref={mapEl} className="map" aria-label="Mapa para marcar la ubicación" />
        <p className="mut">{pos ? `Lat ${pos.lat.toFixed(5)} · Lon ${pos.lon.toFixed(5)} · origen ${pos.src}` : "Sin ubicación todavía."}</p>
        <div className="row"><button>Guardar pluviómetro</button><button type="button" className="sec" onClick={onCancel}>Cancelar</button></div>
      </form>
    </main>
  );
}
