import { useEffect, useState } from "react";
import { fetchJSON, postJSON } from "../api";

export default function LogsPanel() {
  const [logs, setLogs] = useState([]);
  const [filter, setFilter] = useState({ source: "", level: "" });
  const [ingested, setIngested] = useState(null);

  const load = () => {
    const q = new URLSearchParams({ limit: "200" });
    if (filter.source) q.set("source", filter.source);
    if (filter.level) q.set("level", filter.level);
    fetchJSON(`/api/logs?${q}`).then(setLogs).catch(() => {});
  };

  useEffect(load, [filter]);

  async function ingestNow() {
    const r = await postJSON("/api/logs/ingest", {});
    setIngested(r.ingested);
    load();
  }

  const levels = ["CRITICAL", "ERROR", "WARNING", "INFO"];

  return (
    <div>
      <header className="page-header">
        <h2>Log Ingestion</h2>
        <p>Live parsing from auth.log, syslog, journalctl + sample logs.</p>
      </header>

      <div className="panel actions-row">
        <button className="btn-action" onClick={ingestNow}>Ingest Logs Now</button>
        {ingested !== null && <span className="muted">Last ingest: {ingested} entries</span>}
        <select value={filter.level} onChange={(e) => setFilter({ ...filter, level: e.target.value })}>
          <option value="">All levels</option>
          {levels.map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
        <input placeholder="Filter source..." value={filter.source}
          onChange={(e) => setFilter({ ...filter, source: e.target.value })} />
      </div>

      <div className="panel">
        <h3>Log Entries ({logs.length})</h3>
        <table>
          <thead><tr><th>Time</th><th>Source</th><th>Level</th><th>Message</th></tr></thead>
          <tbody>
            {logs.map((l) => (
              <tr key={l.id} className={l.level === "CRITICAL" ? "warn-row" : ""}>
                <td>{l.created_at ? new Date(l.created_at).toLocaleString() : ""}</td>
                <td>{l.source}</td>
                <td><span className={`badge ${l.level === "CRITICAL" ? "critical" : l.level === "ERROR" ? "high" : "low"}`}>{l.level}</span></td>
                <td>{l.message}</td>
              </tr>
            ))}
            {!logs.length && <tr><td colSpan={4} className="muted">No logs yet. Run seeder or ingest.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
