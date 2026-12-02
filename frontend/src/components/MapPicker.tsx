import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef, useState } from "react";

export type Pos = { lat: number; lon: number; src: "GPS" | "MAP" | "MANUAL"; acc?: number };

const icon = L.divIcon({ className: "pin", html: "<span></span>", iconSize: [22, 22], iconAnchor: [11, 22] });

/** Mapa para marcar o mover un pluviómetro: GPS del celular, tocar el mapa o arrastrar el pin. */
export default function MapPicker({ value, onChange }: { value: Pos | null; onChange: (p: Pos) => void }) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map>();
  const marker = useRef<L.Marker>();
  const cb = useRef(onChange); cb.current = onChange;
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (!el.current || map.current) return;
    const m = L.map(el.current).setView(value ? [value.lat, value.lon] : [-33.68, -65.46], value ? 14 : 8);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(m);
    m.on("click", (e: L.LeafletMouseEvent) => cb.current({ lat: e.latlng.lat, lon: e.latlng.lng, src: "MAP" }));
    map.current = m;
    return () => { m.remove(); map.current = undefined; marker.current = undefined; };
  }, []);

  useEffect(() => {
    if (!value || !map.current) return;
    if (!marker.current) {
      marker.current = L.marker([value.lat, value.lon], { draggable: true, icon }).addTo(map.current);
      marker.current.on("dragend", () => { const p = marker.current!.getLatLng(); cb.current({ lat: p.lat, lon: p.lng, src: "MAP" }); });
    } else marker.current.setLatLng([value.lat, value.lon]);
  }, [value?.lat, value?.lon]);

  function gps() {
    if (!navigator.geolocation) { setMsg("Este navegador no tiene GPS. Tocá el mapa."); return; }
    setMsg("Buscando GPS…");
    navigator.geolocation.getCurrentPosition(
      (p) => { cb.current({ lat: p.coords.latitude, lon: p.coords.longitude, src: "GPS", acc: p.coords.accuracy });
        map.current?.setView([p.coords.latitude, p.coords.longitude], 15); setMsg(`GPS ±${Math.round(p.coords.accuracy)} m. Podés mover el pin.`); },
      () => setMsg("No se pudo usar el GPS. Tocá el mapa para marcar el punto."),
      { enableHighAccuracy: true, timeout: 10000 });
  }

  return (
    <div className="picker">
      <div className="row"><button type="button" className="sec" onClick={gps}>Usar mi ubicación</button>
        <span className="mut">{msg || "O tocá el mapa para poner el pin."}</span></div>
      <div ref={el} className="map" aria-label="Mapa para marcar la ubicación" />
      <p className="mut">{value ? `Lat ${value.lat.toFixed(5)} · Lon ${value.lon.toFixed(5)} · origen ${value.src}` : "Sin ubicación todavía."}</p>
    </div>
  );
}
