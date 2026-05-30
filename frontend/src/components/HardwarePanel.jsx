import { useEffect, useState } from "react";
import { fetchJSON, postJSON } from "../api";

export default function HardwarePanel() {
  const [usb, setUsb] = useState([]);
  const [hw, setHw] = useState([]);

  useEffect(() => {
    const load = () => {
      fetchJSON("/api/usb/events?limit=30").then(setUsb).catch(() => {});
      fetchJSON("/api/hardware/events?limit=30").then(setHw).catch(() => {});
    };
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, []);

  return (
    <div>
      <header className="page-header">
        <h2>Hardware Security</h2>
        <p>USB attack detector, camera motion monitor, GPIO door sensors.</p>
      </header>

      <div className="grid-3 info-box">
        <div className="panel">
          <h3>USB Monitor</h3>
          <pre className="code-block">python hardware/usb_monitor.py</pre>
        </div>
        <div className="panel">
          <h3>Camera Monitor</h3>
          <pre className="code-block">python hardware/camera_monitor.py</pre>
        </div>
        <div className="panel">
          <h3>GPIO / Door Sensor</h3>
          <pre className="code-block">python hardware/gpio_monitor.py --simulate</pre>
        </div>
      </div>

      <div className="grid-2">
        <div className="panel">
          <h3>USB Events ({usb.length})</h3>
          <table>
            <thead><tr><th>Action</th><th>Product</th><th>Risk</th><th>Analysis</th></tr></thead>
            <tbody>
              {usb.map((e) => (
                <tr key={e.id} className={e.risk_level === "critical" ? "warn-row" : ""}>
                  <td>{e.action}</td><td>{e.product}</td>
                  <td><span className={`badge ${e.risk_level}`}>{e.risk_score}</span></td>
                  <td>{e.ai_analysis?.slice(0, 60)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="panel">
          <h3>Camera & GPIO Events ({hw.length})</h3>
          <table>
            <thead><tr><th>Type</th><th>Device</th><th>Action</th><th>Risk</th></tr></thead>
            <tbody>
              {hw.map((e) => (
                <tr key={e.id} className={e.risk_level === "critical" ? "warn-row" : ""}>
                  <td>{e.device_type}</td><td>{e.device_name}</td>
                  <td>{e.action}</td>
                  <td><span className={`badge ${e.risk_level}`}>{e.risk_level}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
