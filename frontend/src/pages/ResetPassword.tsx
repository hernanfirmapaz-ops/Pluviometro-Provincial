import { FormEvent, useState } from "react";
import { api } from "../lib/api";

/** Enlace de un solo uso (#clave=…): elegir una clave nueva y entrar (D50). */
export default function ResetPassword({ token, onDone, onCancel }: { token: string; onDone: () => void; onCancel: () => void }) {
  const [p1, setP1] = useState("");
  const [p2, setP2] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault(); setMsg("");
    if (p1 !== p2) { setMsg("Las dos claves no coinciden."); return; }
    setBusy(true);
    try { await api.reset(token, p1); onDone(); }
    catch (err) { setMsg(err instanceof Error ? err.message : "No se pudo conectar."); setBusy(false); }
  }

  return (
    <main className="wrap narrow">
      <h1>Elegí una clave nueva</h1>
      <form className="card" onSubmit={submit}>
        <label>Clave nueva (mín. 8)<input type="password" value={p1} onChange={(e) => setP1(e.target.value)} required minLength={8} autoComplete="new-password" autoFocus /></label>
        <label>Repetila<input type="password" value={p2} onChange={(e) => setP2(e.target.value)} required minLength={8} autoComplete="new-password" /></label>
        <button disabled={busy}>{busy ? "Guardando…" : "Guardar y entrar"}</button>
        <p className="mut" style={{ margin: 0 }}>Al cambiarla se cierran las sesiones abiertas en otros celulares.</p>
        {msg && <p className="err" role="alert">{msg}</p>}
      </form>
      <button className="link" onClick={onCancel}>Cancelar</button>
    </main>
  );
}
