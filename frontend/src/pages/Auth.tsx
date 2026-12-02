import { FormEvent, useState } from "react";
import { api, ApiError } from "../lib/api";
import { InstallHint } from "../components/Share";

export default function Auth({ onDone, onMap }: { onDone: () => void; onMap: () => void }) {
  const [mode, setMode] = useState<"reg" | "in">("reg");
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
      <InstallHint />
      <h1>Pluviómetro Provincial de San Luis</h1>
      <p className="mut">Registrá la lluvia de tus pluviómetros y conservá el historial.</p>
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
      <button className="sec wide" onClick={onMap}>Ver el mapa de lluvias sin registrarme</button>
    </main>
  );
}
