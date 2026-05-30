import { useEffect, useState } from "react";
import { fetchJSON } from "../api";

export default function AlertsPanel({ live }) {
  const [alerts, setAlerts] = useState(live?.alerts ?? []);

  useEffect(() => {
    fetchJSON("/api/alerts").then(setAlerts).catch(() => {});
  }, [live?.alerts]);

  return (
    <div>
      <header className="page-header">
        <h2>Security Alerts</h2>
        <p>Automated alerts from threat engine, USB detector, and security events.</p>
      </header>
      <div className="alert-list full">
        {alerts.map((a) => (
          <div key={a.id} className={`alert-item ${a.severity}`}>
            <div className="alert-head">
              <strong>{a.title}</strong>
              <span className="badge">{a.category}</span>
            </div>
            <p>{a.message}</p>
            <small>{a.created_at ? new Date(a.created_at).toLocaleString() : ""}</small>
          </div>
        ))}
        {!alerts.length && <p className="muted">No alerts recorded.</p>}
      </div>
    </div>
  );
}
