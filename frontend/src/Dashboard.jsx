import { useEffect, useState } from "react";
import { api } from "./api.js";

const COLORS = { glioma: "#f43f5e", meningioma: "#f59e0b", pituitary: "#8b5cf6", notumor: "#10b981" };

export default function Dashboard({ user, onOpen, onNew }) {
  const [s, setS] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/api/stats").then(setS).catch((e) => setError(e.message)); }, []);
  if (error) return <p className="error">{error}</p>;
  if (!s) return <p className="muted">Loading dashboard…</p>;

  const reviewed = s.agree + s.disagree;
  const agreement = reviewed ? Math.round((s.agree / reviewed) * 100) + "%" : "–";
  const maxDay = Math.max(1, ...s.days.map((d) => d[1]));

  // donut chart: prathi class ki oka rangu mukka
  let start = 0;
  const slicesOfPie = Object.entries(s.classes).map(([name, n]) => {
    const end = start + (s.slices ? (n / s.slices) * 100 : 0);
    const part = `${COLORS[name]} ${start}% ${end}%`;
    start = end;
    return part;
  });
  const hour = new Date().getHours();
  const greet = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";

  const kpis = [
    ["🗂", "Total cases", s.total, "k1"],
    ["⚠️", "Flagged slices", `${s.flagged} / ${s.slices}`, "k2"],
    ["✍️", "Signed reports", s.signed, "k3"],
    ["🤝", "Agreement with AI", agreement, "k4"],
  ];

  return (
    <>
      <section className="welcome">
        <div>
          <h1>{greet}, {user}</h1>
          <p>{s.total - s.signed} case(s) waiting for your review.</p>
        </div>
        <button onClick={onNew}>➕ Start new review</button>
      </section>

      <section className="kpis">
        {kpis.map(([icon, label, value, cls]) => (
          <div key={label} className={`kpi ${cls}`}><span>{icon}</span><b>{value}</b>{label}</div>
        ))}
      </section>

      <div className="two">
        <section className="card">
          <h2>Model suggestions by class</h2>
          <div className="donutRow">
            <div className="donut" style={{ background: s.slices ? `conic-gradient(${slicesOfPie.join(",")})` : "#e5e7eb" }}>
              <div><b>{s.slices}</b>slices</div>
            </div>
            <ul className="legend">
              {Object.entries(s.classes).map(([name, n]) => (
                <li key={name}><i style={{ background: COLORS[name] }} />{name}<b>{n}</b></li>
              ))}
            </ul>
          </div>
        </section>

        <section className="card">
          <h2>Cases per day</h2>
          <div className="bars">
            {s.days.map(([day, n]) => (
              <div key={day}><b>{n}</b><span style={{ height: `${(n / maxDay) * 130}px` }} />{day.slice(5)}</div>
            ))}
            {!s.days.length && <p className="muted">No data yet.</p>}
          </div>
        </section>
      </div>

      <section className="card">
        <h2>Priority worklist <span className="muted">highest abnormal score first</span></h2>
        {s.queue.map((q) => (
          <button key={q.id} className="work" onClick={() => onOpen(q.id)}>
            <b>{q.code}</b>
            <span>{q.flagged} of {q.slices} flagged</span>
            <progress value={q.top} max="1" />
            <span className={`tag ${q.flagged ? "red" : "green"}`}>{Math.round(q.top * 100)}%</span>
          </button>
        ))}
        {!s.queue.length && <p className="muted">Nothing waiting. 🎉</p>}
      </section>
    </>
  );
}