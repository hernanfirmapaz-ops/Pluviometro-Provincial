import { useEffect, useState } from "react";
import { tourSeen } from "../lib/guest";

// Mini asistente: 5 pasos, se muestra la primera vez y se reabre con el botón "?".
const STEPS: { icon: string; title: string; text: string }[] = [
  { icon: "🌧️", title: "Bienvenido", text: "Esta app junta la lluvia que miden productores y agrónomos de San Luis, junto con las 59 estaciones de la REM (Red de Estaciones Meteorológicas de San Luis). Cada dato suma para saber dónde llovió de verdad." },
  { icon: "📏", title: "Medí con lo que tengas", text: "Pluviómetro, una lata de durazno, un balde… o nada: también podés avisar solo si llovió. La app te dice cómo leer cada uno y calcula los mm del balde." },
  { icon: "✍️", title: "Cargá en 10 segundos", text: "Elegí la fecha, escribí los mm y Guardar. Sin señal también funciona: se guarda en el celular y se envía sola cuando vuelve la conexión." },
  { icon: "🗺️", title: "Mirá el mapa", text: "Lluvia del día y del período en toda la provincia. Tu punto se muestra con ubicación aproximada (±2 km), nunca tu nombre ni el lugar exacto." },
  { icon: "🔐", title: "Tu historial, con cuenta", text: "Sin cuenta podés probar: lo que cargues queda solo en este celular. Con una cuenta gratis guardás todo el historial, lo ves desde cualquier equipo y se compara con la estación REM más cercana." },
];

export default function Tour({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [i, setI] = useState(0);
  useEffect(() => { if (open) setI(0); }, [open]);
  useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, [open]);
  if (!open) return null;
  const close = () => { tourSeen.set(); onClose(); };
  const s = STEPS[i], last = i === STEPS.length - 1;
  return (
    <div className="tour-bg" role="dialog" aria-modal="true" aria-labelledby="tour-t" onClick={close}>
      <div className="tour" onClick={(e) => e.stopPropagation()}>
        <div className="tour-ic" aria-hidden="true">{s.icon}</div>
        <h2 id="tour-t">{s.title}</h2>
        <p>{s.text}</p>
        <div className="dots" aria-label={`Paso ${i + 1} de ${STEPS.length}`}>
          {STEPS.map((_, j) => <button key={j} className={j === i ? "on" : ""} aria-label={`Paso ${j + 1}`} onClick={() => setI(j)} />)}
        </div>
        <div className="row between">
          <button className="link" onClick={close}>{last ? "" : "Saltar"}</button>
          <div className="row">
            {i > 0 && <button className="sec" onClick={() => setI(i - 1)}>Atrás</button>}
            <button onClick={() => (last ? close() : setI(i + 1))}>{last ? "¡Listo!" : "Siguiente"}</button>
          </div>
        </div>
      </div>
    </div>
  );
}
