import { useEffect, useState } from "react";
import { api, EventIntensity, EventKind, isNetworkError, WeatherEventT } from "../lib/api";
import { EVENT_KINDS, INTENSITIES, intensityLabel, kindOf } from "../lib/events";

/** "¿Hubo granizo, helada o viento fuerte?" para el punto y la fecha elegidos en Cargar (D54). Necesita conexión. */
export default function EventsCard({ gid, date }: { gid: string; date: string }) {
  const [list, setList] = useState<WeatherEventT[]>([]);
  const [kind, setKind] = useState<EventKind | null>(null);
  const [intensity, setIntensity] = useState<EventIntensity | null>(null);
  const [comment, setComment] = useState("");
  const [msg, setMsg] = useState<{ ok?: boolean; t: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () => { if (gid && date) api.events(gid, date, date).then(setList).catch(() => setList([])); };
  useEffect(() => { load(); setKind(null); setIntensity(null); setComment(""); setMsg(null); }, [gid, date]);

  async function save() {
    if (!kind || !intensity) return;
    setBusy(true); setMsg(null);
    try {
      await api.saveEvent({ gauge_id: gid, observation_date: date, kind, intensity, comment: comment.trim() || null });
      setMsg({ ok: true, t: `Guardado: ${kindOf(kind).label.toLowerCase()} ${intensityLabel(intensity)} el ${date.split("-").reverse().join("/")}.` });
      setKind(null); setIntensity(null); setComment(""); load();
    } catch (e) {
      setMsg({ t: isNetworkError(e) ? "Para cargar granizo, helada o viento hace falta conexión." : e instanceof Error ? e.message : "Error." });
    } finally { setBusy(false); }
  }
  async function remove(e: WeatherEventT) {
    if (!confirm(`¿Borrar ${kindOf(e.kind).label.toLowerCase()} del ${e.observation_date.split("-").reverse().join("/")}?`)) return;
    try { await api.deleteEvent(e.id); load(); } catch { setMsg({ t: "No se pudo borrar. Probá con conexión." }); }
  }

  return (
    <section className="card events" aria-label="Granizo, helada o viento fuerte">
      <h2>¿Hubo granizo, helada o viento fuerte?</h2>
      {list.length > 0 && (
        <ul className="evlist">{list.map((e) => (
          <li key={e.id}><span>{kindOf(e.kind).icon} <b>{kindOf(e.kind).label}</b> {intensityLabel(e.intensity)}{e.comment ? ` · ${e.comment}` : ""}</span>
            <button className="link" onClick={() => remove(e)} aria-label={`Borrar ${kindOf(e.kind).label}`}>Borrar</button></li>))}
        </ul>)}
      <div className="chips" role="group" aria-label="Qué pasó">
        {EVENT_KINDS.map((k) => <button key={k.id} type="button" className={"chip" + (kind === k.id ? " on" : "")} aria-pressed={kind === k.id}
          onClick={() => { setKind(kind === k.id ? null : k.id); setIntensity(null); setMsg(null); }}>{k.icon} {k.label}</button>)}
      </div>
      {kind && <>
        <span className="lbl">¿Qué tan fuerte?</span>
        <div className="levels" role="radiogroup" aria-label="Intensidad">
          {INTENSITIES.map((i) => (
            <label key={i.id} className={"level" + (intensity === i.id ? " on" : "")}>
              <input type="radio" name="int" checked={intensity === i.id} onChange={() => setIntensity(i.id)} />
              <b>{i.label}</b><span className="mut">{kindOf(kind).levels[i.id]}</span>
            </label>))}
        </div>
        <label>Comentario (opcional)<input value={comment} maxLength={500} onChange={(e) => setComment(e.target.value)} placeholder="Ej.: piedra del tamaño de una nuez" /></label>
        <button type="button" onClick={save} disabled={!intensity || busy}>{busy ? "Guardando…" : "Guardar"}</button>
      </>}
      {msg && <p className={msg.ok ? "ok" : "err"} role="status">{msg.t}</p>}
    </section>
  );
}
