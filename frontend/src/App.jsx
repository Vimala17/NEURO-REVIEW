import { useEffect, useState } from "react";
import { api } from "./api.js";
import Auth from "./Auth.jsx";
import CaseView from "./CaseView.jsx";
import Dashboard from "./Dashboard.jsx";

export default function App() {
  const [user, setUser] = useState(undefined);       // undefined = check chesthunnam
  useEffect(() => { api("/api/me").then((d) => setUser(d.name)).catch(() => setUser(null)); }, []);
  if (user === undefined) return <p className="loading">Loading…</p>;
  if (!user) return <Auth onLogin={setUser} />;
  return <Workspace user={user} onLogout={() => api("/api/logout", "POST").finally(() => setUser(null))} />;
}

function Workspace({ user, onLogout }) {
  const [page, setPage] = useState("home");          // home | new | history | case
  const [cases, setCases] = useState([]);
  const [current, setCurrent] = useState(null);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  const refresh = () => api("/api/cases").then(setCases).catch((e) => setError(e.message));
  useEffect(() => { refresh(); }, []);

  function show(c) { setCurrent(c); setPage("case"); setError(""); }
  const open = (id) => api(`/api/cases/${id}`).then(show).catch((e) => setError(e.message));
  const [dark, setDark] = useState(() => localStorage.getItem("theme") === "dark");

  useEffect(() => {                                   // dark / light theme
    document.body.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  async function remove(c) {
    if (!window.confirm(`Delete draft ${c.code}?`)) return;
    try { await api(`/api/cases/${c.id}`, "DELETE"); refresh(); }
    catch (e) { setError(e.message); }
  }

  function exportCsv() {                              // history ni Excel file ga
    const safe = (v) => `"${String(v).replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`;
    const rows = [["Case ID", "Date", "Slices", "Flagged", "Status"],
      ...cases.map((c) => [c.code, c.created, c.slices, c.flagged, c.status])];
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([rows.map((r) => r.map(safe).join(",")).join("\n")], { type: "text/csv" }));
    link.download = "cases.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return (
    <div className="shell">
      <aside>
        <div className="logo">🧠 NeuroReview</div>
        <div className="tabs">
          <button className={page === "home" ? "nav on" : "nav"} onClick={() => setPage("home")}>📊 Dashboard</button>
          <button className={page === "new" ? "nav on" : "nav"} onClick={() => setPage("new")}>➕ New review</button>
          <button className={page === "history" ? "nav on" : "nav"} onClick={() => { refresh(); setPage("history"); }}>🗂 Case history</button>
        </div>
        <button className="nav" onClick={() => setDark(!dark)}>{dark ? "☀️ Light mode" : "🌙 Dark mode"}</button>
        <div className="who">👩‍⚕️ {user}<button className="nav" onClick={onLogout}>Log out</button></div>
      </aside>

      <main>
        <div className="banner">Research prototype · Not a diagnosis · The radiologist makes the final call</div>
        {error && <p className="error">{error}</p>}

        {page === "home" && <Dashboard user={user} onOpen={open} onNew={() => setPage("new")} />}

        {page === "new" && <Upload onDone={(c) => { show(c); refresh(); }} />}

        {page === "history" && (
          <section className="card">
            <div className="head"><h2>Case history</h2><button className="soft" disabled={!cases.length} onClick={exportCsv}>⬇ Export CSV</button></div>
            <input className="search" placeholder="Search case ID" value={search} onChange={(e) => setSearch(e.target.value)} />
            <div className="scroll">
              <table className="history">
                <thead><tr><th>Case ID</th><th>Date</th><th>Flagged</th><th>Status</th><th /></tr></thead>
                <tbody>
                  {cases.filter((c) => c.code.toLowerCase().includes(search.toLowerCase())).map((c) => (
                    <tr key={c.id}>
                      <td>{c.code}</td><td>{c.created}</td><td>{c.flagged} / {c.slices}</td>
                      <td><span className={`tag ${c.status === "signed" ? "green" : "amber"}`}>{c.status}</span></td>
                      <td><button className="soft" onClick={() => open(c.id)}>Open</button>
                        {c.status !== "signed" && <button className="link small" onClick={() => remove(c)}>Delete</button>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!cases.length && <p className="muted">No cases yet.</p>}
          </section>
        )}

        {page === "case" && current && <CaseView key={current.id} data={current} onSaved={(c) => { setCurrent(c); refresh(); }} />}
      </main>
    </div>
  );
}

function Upload({ onDone }) {
  const [files, setFiles] = useState([]);
  const [code, setCode] = useState("");
  const [useLlm, setUseLlm] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function analyze() {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    form.append("case_code", code);
    form.append("use_llm", useLlm);                    // idi pampakapothe Groq vaadadu
    setBusy(true);
    setError("");
    try { onDone(await api("/api/analyze", "POST", form)); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  return (
    <section className="card">
      <h2>New review</h2>
      <label>Case ID (no patient names)<input value={code} onChange={(e) => setCode(e.target.value)} placeholder="e.g. MRI-001" /></label>
      <label className="drop"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => { e.preventDefault(); setFiles([...e.dataTransfer.files]); }}>
        <span>📤 Drag MRI slices here, or click to choose</span>
        <b>{files.length ? `${files.length} file(s) selected` : "JPG or PNG"}</b>
        <input type="file" multiple hidden accept="image/png,image/jpeg" onChange={(e) => setFiles([...e.target.files])} />
      </label>
      <label className="check"><input type="checkbox" checked={useLlm} onChange={(e) => setUseLlm(e.target.checked)} /> AI written summary (sends slice scores to Groq, not images)</label>
      {files.length > 0 && <div className="thumbs">{files.map((f, i) => <Thumb key={i} file={f} />)}</div>}
      {busy && <div className="scan">Model scanning {files.length} slice(s)…</div>}
      {error && <p className="error">{error}</p>}
      <button className="primary" disabled={!files.length || busy} onClick={analyze}>{busy ? "Analyzing…" : "Analyze"}</button>
    </section>
  );
}

function Thumb({ file }) {                            // upload mundu preview
  const [url, setUrl] = useState("");
  useEffect(() => {
    const u = URL.createObjectURL(file);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);
  return url ? <img src={url} alt={file.name} title={file.name} /> : null;
}