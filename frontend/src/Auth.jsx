import { useState } from "react";
import { api } from "./api.js";

export default function Auth({ onLogin }) {
  const [mode, setMode] = useState("login");     // login leda signup
  const [form, setForm] = useState({ name: "", username: "", password: "", confirm: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const signup = mode === "signup";
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError("");
    if (signup && form.password !== form.confirm) return setError("Passwords do not match");
    setBusy(true);
    try {
      const user = await api(`/api/${mode}`, "POST", form);
      onLogin(user.name);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth">
      <section className="hero">
        <div className="logo">🧠 NeuroReview</div>
        <h1>Brain MRI review,<br />with the radiologist in charge.</h1>
        <ul>
          <li>Flags slices that may be abnormal</li>
          <li>Drafts a summary you can edit</li>
          <li>Keeps your case history and sign-off</li>
        </ul>
        <small>Research prototype. Not a medical device.</small>
      </section>
      <form className="auth-card" onSubmit={submit}>
        <h2>{signup ? "Create account" : "Welcome back"}</h2>
        {signup && <label>Full name<input value={form.name} onChange={set("name")} placeholder="Dr. Name" required /></label>}
        <label>Username<input value={form.username} onChange={set("username")} required minLength={3} /></label>
        <label>Password<input type="password" value={form.password} onChange={set("password")} required minLength={signup ? 8 : 1} /></label>
        {signup && <label>Confirm password<input type="password" value={form.confirm} onChange={set("confirm")} required /></label>}
        {error && <p className="error">{error}</p>}
        <button className="primary wide" disabled={busy}>{busy ? "Please wait…" : signup ? "Sign up" : "Log in"}</button>
        <button type="button" className="link" onClick={() => { setMode(signup ? "login" : "signup"); setError(""); }}>
          {signup ? "Already have an account? Log in" : "New here? Create an account"}
        </button>
      </form>
    </div>
  );
}