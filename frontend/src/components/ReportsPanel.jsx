import { useEffect, useState } from "react";
import { fetchJSON, postJSON } from "../api";

export default function ReportsPanel({ theme, setTheme }) {
  const [timeline, setTimeline] = useState([]);
  const [result, setResult] = useState(null);

  useEffect(() => {
    fetchJSON("/api/ext/timeline?limit=80").then(setTimeline).catch(() => {});
  }, []);

  async function sendEmail() {
    try {
      setResult(await postJSON("/api/ext/report/email", {}));
    } catch (e) { setResult({ error: String(e) }); }
  }

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div><span className="eyebrow">D2 – D6</span><h2>Reports & Timeline</h2>
          <p>PDF reports, email digest, event timeline, theme toggle.</p></div>
      </header>

      <div className="grid-2">
        <div className="panel glass">
          <h3>📄 D2 — PDF Security Report</h3>
          <p className="muted">Download full security assessment PDF.</p>
          <a className="btn-action" href="/api/ext/report/pdf" download="cyberguard-report.pdf">Download PDF</a>
        </div>
        <div className="panel glass">
          <h3>📧 D3 — Email Daily Digest</h3>
          <p className="muted">Send security summary to configured email.</p>
          <button className="btn-action" onClick={sendEmail}>Send Digest Now</button>
        </div>
        <div className="panel glass">
          <h3>🎨 D6 — Theme</h3>
          <p className="muted">Switch between dark and light mode.</p>
          <div className="actions-row">
            <button className={`btn-action ${theme === "dark" ? "" : "chip"}`} onClick={() => setTheme("dark")}>Dark</button>
            <button className={`btn-action ${theme === "light" ? "" : "chip"}`} onClick={() => setTheme("light")}>Light</button>
          </div>
        </div>
      </div>

      <div className="panel glass">
        <h3>📅 D5 — Security Timeline</h3>
        <div className="timeline">
          {timeline.map((ev, i) => (
            <div key={i} className={`timeline-item ${ev.severity}`}>
              <div className="timeline-dot" />
              <div className="timeline-content">
                <span className="timeline-type">{ev.type}</span>
                <strong>{ev.title}</strong>
                <small>{ev.time ? new Date(ev.time).toLocaleString() : ""}</small>
              </div>
            </div>
          ))}
          {!timeline.length && <p className="muted">No timeline events yet.</p>}
        </div>
      </div>

      {result && <div className="panel glass"><pre className="code-block">{JSON.stringify(result, null, 2)}</pre></div>}
    </div>
  );
}
