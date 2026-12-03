import { FormEvent, useState } from "react";
import { fmtMM, todayAR } from "../lib/api";
import { guest, GuestData, GuestReading } from "../lib/guest";
import { containerMM, dayLabel, dayText, Instrument, INSTRUMENTS, INTENSITY, Qualifier } from "../lib/reading";
import { Guide } from "./NewGauge";
import MapPicker, { Pos } from "../components/MapPicker";

/** Carga sin cuenta: queda solo en este celular hasta que el usuario cree una cuenta. */
export default function GuestHome({ onRegister }: { onRegister: () => void }) {
  const today = todayAR();
  const [g, setG] = useState<GuestData>(guest.get());
  const [date, setDate] = useState(today);
  const [mm, setMm] = useState("");
  const [ml, setMl] = useState("");
  const [diam, setDiam] = useState(g.diameter_cm ? String(g.diameter_cm) : "");
  const [qual, setQual] = useState<Qualifier | null>(null);
  const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null);
  const inst = g.instrument;
  const [showMap, setShowMap] = useState(!g.pos);
  const setPos = (p: Pos) => { const n = { ...guest.get(), pos: p }; guest.set(n); setG(n); };

  const setInst = (i: Instrument) => { const n = { ...g, instrument: i }; guest.set(n); setG(n); setQual(null); setMsg(null); };
  const num = (s: string) => Number(s.replace(",", "."));
  const calc = inst === "CONTAINER" ? containerMM(num(ml), num(diam)) : null;

  function save(r: Omit<GuestReading, "id" | "saved_at">) {
    const n = guest.add(r);
    if (inst === "CONTAINER") { n.diameter_cm = num(diam); guest.set(n); }
    setG(n); setMm(""); setMl(""); setQual(null);
    setMsg({ ok: true, t: `Guardado en este celular: ${dayText({ status: r.status, rainfall_mm: r.mm, qualifier: r.qualifier })}${r.status.startsWith("RECORDED") && r.qualifier !== "TRACE" ? " mm" : ""}.` });
  }

  function submit(e: FormEvent) {
    e.preventDefault(); setMsg(null);
    if (date > today) return setMsg({ ok: false, t: "La fecha no puede ser futura." });
    if (qual === "TRACE") return save({ date, status: "RECORDED_RAIN", mm: "0", qualifier: "TRACE" });
    let v = inst === "CONTAINER" ? calc : num(mm);
    if (inst === "CONTAINER" && !(num(diam) >= 3 && num(diam) <= 100)) return setMsg({ ok: false, t: "Medí el ancho de la boca (3 a 100 cm)." });
    if (v === null || !(v >= 0) || v > 400) return setMsg({ ok: false, t: "Escribí un valor entre 0 y 400 mm." });
    v = Math.round(v * 10) / 10;
    save({ date, status: v > 0 ? "RECORDED_RAIN" : "RECORDED_ZERO", mm: String(v), qualifier: qual === "OVERFLOW" && v > 0 ? "OVERFLOW" : null });
  }

  const total = g.readings.reduce((s, r) => s + (r.status === "RECORDED_RAIN" ? Number(r.mm) : 0), 0);
  return (
    <main className="wrap">
      <div className="guestbar" role="note">
        <span><b>Modo sin cuenta.</b> Lo que cargues queda solo en este celular y no aparece en el mapa.</span>
        <button onClick={onRegister}>Crear cuenta gratis</button>
      </div>
      <h1>Cargar lluvia</h1>
      <section className="card" style={{ marginBottom: 14 }}>
        <div className="row between"><b>📍 ¿Dónde medís?</b>
          {g.pos && <button type="button" className="link" onClick={() => setShowMap(!showMap)}>{showMap ? "Listo" : "Cambiar"}</button>}</div>
        {g.pos && !showMap
          ? <span className="mut">Ubicación marcada ({g.pos.lat.toFixed(3)}, {g.pos.lon.toFixed(3)}). Se usa al crear tu cuenta.</span>
          : <><span className="mut">Usá el GPS o tocá el mapa. Queda en este celular; al crear tu cuenta se usa para tu punto de medición.</span>
            <MapPicker value={g.pos ?? null} onChange={setPos} /></>}
      </section>
      <form className="card" onSubmit={submit}>
        <label>¿Con qué medís?<select value={inst} onChange={(e) => setInst(e.target.value as Instrument)}>
          {INSTRUMENTS.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select></label>
        <p className="mut" style={{ margin: 0 }}>{INSTRUMENTS.find((x) => x.id === inst)?.help}</p>
        <label>Fecha<input type="date" value={date} max={today} onChange={(e) => setDate(e.target.value)} required /></label>

        {inst === "NONE" ? (<>
          <span className="lbl">¿Llovió?</span>
          <div className="row">
            {INTENSITY.map((x) => <button type="button" key={x.id} className="sec"
              onClick={() => save({ date, status: "REPORTED_RAIN", mm: "0", qualifier: x.id })}>Sí, {x.label.toLowerCase()}</button>)}
            <button type="button" className="sec" onClick={() => save({ date, status: "REPORTED_DRY", mm: "0", qualifier: null })}>No llovió</button>
          </div>
        </>) : (<>
          {inst === "CONTAINER" ? (<>
            <label>Ancho de la boca<span className="mmwrap"><input className="mm" inputMode="decimal" value={diam} onChange={(e) => setDiam(e.target.value)} placeholder="30" /><b>cm</b></span></label>
            <label>Agua juntada<span className="mmwrap"><input className="mm" inputMode="decimal" value={ml} onChange={(e) => setMl(e.target.value)} placeholder="0" disabled={qual === "TRACE"} /><b>ml</b></span></label>
            {calc !== null && ml && <p className="ok" style={{ margin: 0 }}>= {fmtMM(String(calc))} mm</p>}
          </>) : (
            <label>Lluvia<span className="mmwrap"><input className="mm" inputMode="decimal" value={mm} onChange={(e) => setMm(e.target.value)} placeholder="0" disabled={qual === "TRACE"} autoFocus /><b>mm</b></span></label>)}
          <div className="row">
            <label className="check"><input type="checkbox" checked={qual === "TRACE"} onChange={(e) => setQual(e.target.checked ? "TRACE" : null)} /><span>Llovió menos de 1 mm</span></label>
            {inst !== "RAIN_GAUGE" && <label className="check"><input type="checkbox" checked={qual === "OVERFLOW"} onChange={(e) => setQual(e.target.checked ? "OVERFLOW" : null)} /><span>Rebalsó</span></label>}
          </div>
          {(inst === "CAN" || inst === "CONTAINER") && <Guide />}
          <button>Guardar</button>
        </>)}
        {msg && <p className={msg.ok ? "ok" : "err"} role={msg.ok ? "status" : "alert"}>{msg.t}</p>}
      </form>

      {g.readings.length > 0 && (<>
        <h2>En este celular ({g.readings.length}) · {fmtMM(String(Math.round(total * 10) / 10))} mm</h2>
        <table className="hist"><thead><tr><th>Fecha</th><th className="n">mm</th><th>Estado</th><th /></tr></thead>
          <tbody>{g.readings.map((r) => (
            <tr key={r.id}><td>{r.date}</td><td className="n">{dayText({ status: r.status, rainfall_mm: r.mm, qualifier: r.qualifier })}</td>
              <td>{dayLabel({ status: r.status, rainfall_mm: r.mm, qualifier: r.qualifier })}</td>
              <td><button className="link" aria-label={`Borrar ${r.date}`} onClick={() => setG(guest.remove(r.id))}>Borrar</button></td></tr>))}
          </tbody></table>
        <div className="card acct" style={{ marginTop: 16 }}>
          <b>No pierdas estas {g.readings.length} lecturas</b>
          <span className="mut">Si borrás los datos del navegador o cambiás de celular, se pierden. Creá tu cuenta y las pasamos a tu historial.</span>
          <button onClick={onRegister}>Crear cuenta y guardar</button>
        </div>
      </>)}
    </main>
  );
}
