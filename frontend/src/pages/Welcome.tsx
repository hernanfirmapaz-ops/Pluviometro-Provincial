import { useEffect, useState } from "react";
import { fmtMM, publicApi } from "../lib/api";
import { guest } from "../lib/guest";
import { InstallHint, ShareButtons } from "../components/Share";

type Red = { date: string; withRain: number; total: number; max: { name: string; mm: number } | null };

/** Portada sin cuenta: qué es, lluvia de ayer en la red oficial y tres caminos. */
export default function Welcome({ onGuest, onAuth, onMap, onTour }:
  { onGuest: () => void; onAuth: (m: "reg" | "in") => void; onMap: () => void; onTour: () => void }) {
  const [red, setRed] = useState<Red | null>(null);
  const n = guest.count();

  useEffect(() => {
    publicApi.rem(1).then((r) => {
      const ok = r.stations.filter((s) => s.day_mm !== null);
      const rain = ok.filter((s) => Number(s.day_mm) >= 0.2);
      const top = rain.sort((a, b) => Number(b.day_mm) - Number(a.day_mm))[0];
      setRed({ date: r.date_to, withRain: rain.length, total: ok.length, max: top ? { name: top.name, mm: Number(top.day_mm) } : null });
    }).catch(() => {});
  }, []);

  const f = red && new Date(red.date + "T12:00").toLocaleDateString("es-AR", { weekday: "long", day: "numeric", month: "long" });
  const fecha = f && f[0].toUpperCase() + f.slice(1);
  return (
    <main className="welcome">
      <section className="hero">
        <div className="drop" aria-hidden="true" />
        <p className="kicker">Red colaborativa · San Luis</p>
        <h1>¿Cuánto llovió<br />en tu campo?</h1>
        <p className="lead">Anotá la lluvia en segundos, con pluviómetro o con una lata, y mirá cómo llovió en toda la provincia.</p>
        {red && red.total > 0 && (
          <div className="ayer" aria-live="polite">
            <span className="mut">{fecha} · REM (Red de Estaciones Meteorológicas)</span>
            {red.max ? <b>Llovió en {red.withRain} de {red.total} · máx. {fmtMM(String(red.max.mm))} mm en {red.max.name}</b>
              : <b>Sin lluvia en las {red.total} estaciones</b>}
          </div>)}
      </section>
      <div className="wrap narrow actions">
        <InstallHint />
        <button className="big" onClick={onGuest}>🌧️ Cargar lluvia ahora{n ? ` (${n} guardadas)` : ""}<small>Sin registrarte</small></button>
        <button className="big sec" onClick={onMap}>🗺️ Ver el mapa de lluvias<small>Estaciones oficiales y productores</small></button>
        <div className="card acct">
          <b>¿Querés guardar tu historial?</b>
          <span className="mut">Con una cuenta gratis lo ves desde cualquier celular, se compara con la estación más cercana de la REM (Red de Estaciones Meteorológicas) y aporta al mapa.</span>
          <div className="row"><button onClick={() => onAuth("reg")}>Crear cuenta</button><button className="sec" onClick={() => onAuth("in")}>Ya tengo cuenta</button></div>
        </div>
        <button className="link" onClick={onTour}>❓ ¿Cómo funciona? (1 minuto)</button>
        <section className="card invite">
          <b>Pasale la app a otro productor</b>
          <ShareButtons kind="invitar" compact />
        </section>
      </div>
    </main>
  );
}
