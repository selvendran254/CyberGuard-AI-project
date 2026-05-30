import { useEffect, useState } from "react";
import { fetchJSON } from "../api";

const DEVICES = [
  { id: "h1", name: "H1 RFID Reader", cmd: "python hardware/rfid_reader.py --simulate", icon: "🏷️" },
  { id: "h2", name: "H2 Face Recognition", cmd: "python hardware/face_recognition.py --simulate", icon: "👤" },
  { id: "h3", name: "H3 Smart Door Lock", cmd: "python hardware/door_lock.py", icon: "🚪" },
  { id: "h4", name: "H4 Env Sensors", cmd: "python hardware/env_sensors.py", icon: "🌡️" },
  { id: "h5", name: "H5 Pi SOC Node", cmd: "python hardware/pi_node.py", icon: "🍓" },
  { id: "h6", name: "H6 Alert Buzzer", cmd: "python hardware/buzzer_alert.py", icon: "🔔" },
  { id: "usb", name: "USB Monitor", cmd: "python hardware/usb_monitor.py", icon: "🔌" },
  { id: "cam", name: "Camera Monitor", cmd: "python hardware/camera_monitor.py --simulate", icon: "📷" },
];

export default function HardwareHubPanel() {
  const [events, setEvents] = useState([]);

  useEffect(() => {
    const load = () => fetchJSON("/api/hardware/events?limit=40").then(setEvents).catch(() => {});
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, []);

  const byType = {};
  events.forEach((e) => { byType[e.device_type] = (byType[e.device_type] || 0) + 1; });

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div><span className="eyebrow">H1 – H6</span><h2>Hardware Security Hub</h2>
          <p>RFID, face recognition, door lock, sensors, Pi node, buzzer + USB/camera.</p></div>
        <div className="hero-stat"><span>Hardware Events</span><strong>{events.length}</strong></div>
      </header>

      <div className="hw-grid">
        {DEVICES.map((d) => (
          <div key={d.id} className="hw-card">
            <span className="data-icon">{d.icon}</span>
            <h4>{d.name}</h4>
            <p className="muted">Events: {byType[d.id.replace("h", "").replace("usb", "usb").replace("cam", "camera")] || byType[d.id] || 0}</p>
            <pre className="code-block">{d.cmd}</pre>
          </div>
        ))}
      </div>

      <div className="panel glass">
        <h3>Live Hardware Events</h3>
        <table>
          <thead><tr><th>Type</th><th>Device</th><th>Action</th><th>Risk</th><th>Time</th></tr></thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.id} className={e.risk_level === "critical" ? "warn-row" : ""}>
                <td>{e.device_type}</td><td>{e.device_name}</td><td>{e.action}</td>
                <td><span className={`badge ${e.risk_level}`}>{e.risk_level}</span></td>
                <td>{e.created_at ? new Date(e.created_at).toLocaleString() : ""}</td>
              </tr>
            ))}
            {!events.length && <tr><td colSpan={5} className="muted">Start a hardware monitor script above.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
