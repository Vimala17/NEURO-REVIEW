import { useState } from "react";
import { api } from "./api.js";

export default function CaseView({ data, onSaved }) {
  const [summary, setSummary] = useState(data.summary);
  const [notes, setNotes] = useState(data.notes);
  const [decisions, setDecisions] = useState(data.results.map((r) => r.decision));
  const [filter, setFilter] = useState("all");
  const [zoom, setZoom] = useState(null);            // pedda ga chuse slice
  const [overlay, setOverlay] = useState(false);
  const [bright, setBright] = useState(100);
  const [contrast, setContrast] = useState(100);
  const [message, setMessage] = useState("");
  const locked = data.status === "signed";
  const flagged = data.results.filter((r) => r.flagged).length;
  const pending = data.results.filter((r, i) => r.flagged && !decisions[i]).length;

  // risk ekkuva unna slices mundu
  const list = data.results.map((r, i) => ({ ...r, i }))
    .filter((r) => filter === "all" || (filter === "flagged" ? r.flagged : r.uncertain))
    .sort((a, b) => b.abnormal_prob - a.abnormal_prob);

  async function save(sign) {
    if (sign && !window.confirm("Sign this report? It cannot be edited afterwards.")) return;
    try {
      onSaved(await api(`/api/cases/${data.id}`, "PUT", { summary, notes, decisions, sign }));
      setMessage(sign ? "Report signed." : "Draft saved.");
    } catch (e) { setMessage(e.message); }
  }

  const decide = (i, value) => setDecisions(decisions.map((d, n) => (n === i ? value : d)));

  return (
    <>
      {/* paina okka chupu lo result */}
      <section className={`verdict ${flagged ? "bad" : "ok"}`}>
        <div className="icon">{flagged ? "⚠" : "✓"}</div>
        <div>
          <h2>{flagged ? `${flagged} of ${data.results.length} slice(s) need attention` : "No slice was flagged"}</h2>
          <p>Case {data.code} · {data.created} · {flagged ? "Please check the highlighted slices." : "Please still review all slices."}</p>
        </div>
        <span className="state">{locked ? "✔ Signed" : pending ? `${pending} to review` : "Ready to sign"}</span>
      </section>

      <div className="filters">
        {["all", "flagged", "uncertain"].map((f) => (
          <button key={f} className={filter === f ? "chip on" : "chip"} onClick={() => setFilter(f)}>{f}</button>
        ))}
      </div>

      {list.map((r) => {
        const percent = Math.round(r.abnormal_prob * 100);
        return (
          <article key={r.i} className={`slice result ${r.flagged ? "bad" : "ok"}`}>
            <figure><img src={r.image} alt={r.name} title="Click to zoom" onClick={() => { setOverlay(false); setZoom(r); }} /><figcaption>MRI slice (click to zoom)</figcaption></figure>
            <figure><img src={r.heatmap} alt="model attention" title="Click to zoom" onClick={() => { setOverlay(true); setZoom(r); }} /><figcaption>Where the model looked</figcaption></figure>
            <div className="info-side">
              <h3>{r.name} <small>{r.file}</small></h3>
              <span className={`tag ${r.flagged ? "red" : "green"}`}>{r.flagged ? "⚠ Flagged" : "Not flagged"}</span>
              {r.uncertain && <span className="tag amber">Uncertain</span>}
              <dl>
                <dt>Model suggests</dt><dd>{r.class === "notumor" ? "No tumour" : r.class}</dd>
                <dt>Abnormal score</dt><dd>{percent}%</dd>
              </dl>
              <progress value={r.abnormal_prob} max="1" />
            {r.probs && (
              <ul className="probs">
                {Object.entries(r.probs).map(([name, v]) => (
                  <li key={name}><span>{name}</span><i><em style={{ width: `${v * 100}%` }} /></i><b>{(v * 100).toFixed(1)}%</b></li>
                ))}
              </ul>
            )}
              {locked ? (
                <p className="decision">Radiologist: <b>{r.decision ? `${r.decision}d` : "not marked"}</b></p>
              ) : (
                <div className="decide">
                  <button className={decisions[r.i] === "agree" ? "chip yes" : "chip"} onClick={() => decide(r.i, "agree")}>✓ Agree</button>
                  <button className={decisions[r.i] === "disagree" ? "chip no" : "chip"} onClick={() => decide(r.i, "disagree")}>✗ Disagree</button>
                </div>
              )}
            </div>
          </article>
        );
      })}

      <section className="card">
        <div className="head"><h2>📝 Summary</h2><span className="muted">source: {data.source}</span></div>
        {locked ? <div className="paper">{data.summary}</div>
          : <textarea className="reportText" value={summary} onChange={(e) => setSummary(e.target.value)} />}
        {locked ? <><h3>Radiologist notes</h3><div className="paper">{data.notes || "No notes added."}</div></>
          : <label>Radiologist notes<textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Add your observations" /></label>}
        {locked && <p className="stamp">✔ Signed by {data.signed_by} on {data.signed_at}</p>}
        {message && <p className="info">{message}</p>}
        <div className="actions">
          {!locked && <button className="soft" onClick={() => save(false)}>Save draft</button>}
          {!locked && <button className="primary" disabled={pending > 0} onClick={() => save(true)}>Sign report</button>}
          {locked && <button className="primary" onClick={() => window.print()}>🖨 Print / Save PDF</button>}
        </div>
      </section>

      {/* print lo ee report matrame vasthundi */}
      <section className="report">
        <h1>Brain MRI review report</h1>
        <p>Case {data.code} · {data.created}<br />Signed by {data.signed_by} on {data.signed_at}</p>
        <h2>Images</h2>
        {data.results.map((r) => (
          <div key={r.name} className="printRow">
            <img src={r.image} alt={r.name} />
            <img src={r.heatmap} alt="attention" />
            <p><b>{r.name}</b> ({r.file})<br />{r.flagged ? "Flagged" : "Not flagged"}{r.uncertain ? " · Uncertain" : ""}<br />
              Model suggests {r.class} · abnormal {(r.abnormal_prob * 100).toFixed(1)}%<br />
              Radiologist: {r.decision || "not marked"}</p>
          </div>
        ))}
        <pre>{data.summary}</pre>
        <h2>Notes</h2><pre>{data.notes || "None"}</pre>
        <p>Research prototype. AI output is not a diagnosis.</p>
      </section>

      {zoom && (
        <div className="modal" onClick={() => setZoom(null)}>
          <div onClick={(e) => e.stopPropagation()}>
            <img src={overlay ? zoom.heatmap : zoom.image} alt={zoom.name} style={{ filter: `brightness(${bright}%) contrast(${contrast}%)` }} />
            <label>Brightness<input type="range" min="50" max="200" value={bright} onChange={(e) => setBright(e.target.value)} /></label>
            <label>Contrast<input type="range" min="50" max="200" value={contrast} onChange={(e) => setContrast(e.target.value)} /></label>
            <label className="check"><input type="checkbox" checked={overlay} onChange={(e) => setOverlay(e.target.checked)} /> Show model attention (not a tumour outline)</label>
            <button className="primary" onClick={() => setZoom(null)}>Close</button>
          </div>
        </div>
      )}
    </>
  );
}