import { FormEvent, useState } from "react";
import { api, ApiError } from "../lib/api";
import { InstallHint } from "../components/Share";
import { guest } from "../lib/guest";

export default function Auth({ onDone, onMap, onBack, initial = "reg" }:
  { onDone: () => void; onMap: () => void; onBack?: () => void; initial?: "reg" | "in" }) {
  const [mode, setMode] = useState<"reg" | "in">(initial);
  const pend = guest.count();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [pass, setPass] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [share, setShare] = useState(true);

  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setMsg("");
    try {
      if (mode === "reg") await api.register(email, pass, name, share); else await api.login(email, pass);
      onDone();
    } catch (err) {
      setMsg(err instanceof ApiError && err.status === 409 ? 'Ese correo ya tiene cuenta: tocá "Ya tengo cuenta".'
        : err instanceof Error ? err.message : "No se pudo conectar.");
    } finally { setBusy(false); }
  }

  return (
    <main className="wrap narrow">
      {onBack && <button className="link" onClick={onBack}>← Volver</button>}
      <InstallHint />
      <h1>{mode === "reg" ? "Creá tu cuenta gratis" : "Ingresá"}</h1>
      <p className="mut">{pend ? `Tus ${pend} lecturas cargadas sin cuenta pasan a tu historial en el paso siguiente.`
        : "Guardá tu historial de lluvias y miralo desde cualquier celular."}</p>
      <form className="card" onSubmit={submit}>
        <h2>{mode === "reg" ? "Crear cuenta" : "Ingresar"}</h2>
        {mode === "reg" && <label>Nombre<input value={name} onChange={(e) => setName(e.target.value)} required minLength={2} autoComplete="name" /></label>}
        <label>Correo<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></label>
        <label>Contraseña (mín. 8)<input type="password" value={pass} onChange={(e) => setPass(e.target.value)} required minLength={8}
          autoComplete={mode === "reg" ? "new-password" : "current-password"} /></label>
        {mode === "reg" && <label className="check"><input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} />
          <span>Compartir mis mediciones en el mapa de lluvias de la red. Se muestra el nombre del establecimiento y una
            ubicación aproximada (±2 km), nunca tu nombre ni el punto exacto. Podés cambiarlo para cada pluviómetro.</span></label>}
        <button disabled={busy}>{mode === "reg" ? "Crear cuenta y entrar" : "Entrar"}</button>
        <button type="button" className="sec" onClick={() => { setMode(mode === "reg" ? "in" : "reg"); setMsg(""); }}>
          {mode === "reg" ? "Ya tengo cuenta" : "Crear cuenta nueva"}</button>
        {msg && <p className="err" role="alert">{msg}</p>}
      </form>
      {!onBack && <button className="sec wide" onClick={onMap}>Ver el mapa de lluvias sin registrarme</button>}
    </main>
  );
}
