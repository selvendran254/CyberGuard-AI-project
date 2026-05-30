import { useEffect, useState } from "react";
import { fetchJSON } from "../api";

export default function USBPanel() {
  const [events, setEvents] = useState([]);

  useEffect(() => {
    fetchJSON("/api/usb/events").then(setEvents).catch(() => {});
    const id = setInterval(() => fetchJSON("/api/usb/events").then(setEvents).catch(() => {}), 5000);
    return () => clearInterval(id);
  }, []);

  return (
    <div>
      <header className="page-header">
        <h2>Smart USB Attack Detector</h2>
        <p>Hardware integration — monitors USB insert/remove and scores unknown devices.</p>
      </header>

      <div className="panel info-box">
        <h3>Run Hardware Monitor</h3>
        <pre className="code-block">python hardware/usb_monitor.py --backend http://localhost:8000</pre>
        <p>Requires Linux + pyudev. Unknown USB devices trigger alerts on the dashboard.</p>
      </div>

      <div className="panel">
        <h3>USB Events</h3>
        <table>
          <thead>
            <tr><th>Action</th><th>Vendor</th><th>Product</th><th>Risk</th><th>Analysis</th><th>Time</th></tr>
          </thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.id} className={e.risk_level === "high" || e.risk_level === "critical" ? "warn-row" : ""}>
                <td>{e.action}</td>
                <td>{e.vendor}</td>
                <td>{e.product}</td>
                <td><span className={`badge ${e.risk_level}`}>{e.risk_score}</span></td>
                <td>{e.ai_analysis}</td>
                <td>{e.created_at ? new Date(e.created_at).toLocaleString() : ""}</td>
              </tr>
            ))}
            {!events.length && (
              <tr><td colSpan={6} className="muted">No USB events yet. Start the hardware monitor.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
