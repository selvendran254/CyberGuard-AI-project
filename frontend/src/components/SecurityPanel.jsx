import { useEffect, useState } from "react";
import { fetchJSON } from "../api";
import { Icon } from "./ui/Icons";

export default function SecurityPanel({ live }) {
  const [ports, setPorts] = useState([]);
  const [processes, setProcesses] = useState([]);
  const sec = live?.security;

  useEffect(() => {
    fetchJSON("/api/security/ports").then(setPorts).catch(() => {});
    fetchJSON("/api/security/processes").then(setProcesses).catch(() => {});
  }, []);

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">Real-time</span>
          <h2>Security Monitoring</h2>
          <p>Failed logins, open ports, running processes, and firewall status.</p>
        </div>
        <div className="hero-stat">
          <span>Failed Logins</span>
          <strong className={sec?.failed_login_count > 0 ? "bad" : "ok"}>{sec?.failed_login_count ?? 0}</strong>
        </div>
      </header>

      <div className="grid-2">
        <div className="panel glass">
          <h3><Icon name="key" size={16} /> Failed Login Attempts</h3>
          <div className="table-wrap">
            <table>
              <thead><tr><th>User</th><th>IP</th></tr></thead>
              <tbody>
                {(sec?.recent_failed_logins ?? []).map((a, i) => (
                  <tr key={i} className="warn-row"><td>{a.user}</td><td>{a.ip}</td></tr>
                ))}
                {!sec?.recent_failed_logins?.length && (
                  <tr><td colSpan={2} className="muted">No failed attempts detected.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel glass">
          <h3><Icon name="shield" size={16} /> Firewall</h3>
          <ul className="status-list">
            <li><span>Type</span><strong>{sec?.firewall?.type ?? "—"}</strong></li>
            <li><span>Status</span><span className={sec?.firewall?.active ? "tag ok" : "tag bad"}>{sec?.firewall?.status ?? "Unknown"}</span></li>
          </ul>
          <pre className="code-block mt">{sec?.firewall?.raw?.slice(0, 400) ?? "No firewall data"}</pre>
        </div>
      </div>

      <div className="grid-2">
        <div className="panel glass">
          <h3><Icon name="network" size={16} /> Open Ports</h3>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Port</th><th>Process</th><th>PID</th></tr></thead>
              <tbody>
                {ports.slice(0, 15).map((p) => (
                  <tr key={`${p.port}-${p.pid}`} className={p.port <= 1024 ? "warn-row" : ""}>
                    <td>{p.port}</td><td>{p.process}</td><td>{p.pid}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel glass">
          <h3><Icon name="cpu" size={16} /> Top Processes</h3>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Name</th><th>CPU%</th><th>RAM%</th></tr></thead>
              <tbody>
                {processes.map((p) => (
                  <tr key={p.pid}><td>{p.name}</td><td>{p.cpu_percent}</td><td>{p.memory_percent}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
