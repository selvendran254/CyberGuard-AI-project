import { useEffect, useState } from "react";
import { fetchJSON, postJSON } from "../api";

export default function IntegrationsPanel() {
  const [wazuh, setWazuh] = useState(null);
  const [onion, setOnion] = useState(null);
  const [intelHistory, setIntelHistory] = useState([]);
  const [ip, setIp] = useState("185.220.101.45");
  const [email, setEmail] = useState("");
  const [cve, setCve] = useState("CVE-2024-3400");
  const [result, setResult] = useState(null);

  useEffect(() => {
    fetchJSON("/api/integrations/wazuh").then(setWazuh).catch(() => {});
    fetchJSON("/api/integrations/security-onion").then(setOnion).catch(() => {});
    fetchJSON("/api/intel/history?limit=20").then(setIntelHistory).catch(() => {});
  }, []);

  async function lookup(type) {
    setResult(null);
    let r;
    if (type === "ip") r = await postJSON("/api/intel/ip", { ip });
    else if (type === "email") r = await postJSON("/api/intel/email", { email });
    else if (type === "cve") r = await postJSON("/api/intel/cve", { cve_id: cve });
    setResult(r);
    fetchJSON("/api/intel/history?limit=20").then(setIntelHistory).catch(() => {});
  }

  return (
    <div>
      <header className="page-header">
        <h2>Threat Intelligence & Integrations</h2>
        <p>AbuseIPDB, CVE, HIBP, VirusTotal, Wazuh, Security Onion.</p>
      </header>

      <div className="grid-2">
        <div className="panel">
          <h3>IP Reputation (AbuseIPDB)</h3>
          <div className="actions-row">
            <input value={ip} onChange={(e) => setIp(e.target.value)} placeholder="IP address" />
            <button className="btn-action" onClick={() => lookup("ip")}>Check IP</button>
          </div>
        </div>
        <div className="panel">
          <h3>CVE Lookup</h3>
          <div className="actions-row">
            <input value={cve} onChange={(e) => setCve(e.target.value)} placeholder="CVE-2024-3400" />
            <button className="btn-action" onClick={() => lookup("cve")}>Check CVE</button>
          </div>
        </div>
        <div className="panel">
          <h3>Email Breach (HIBP)</h3>
          <div className="actions-row">
            <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email@example.com" />
            <button className="btn-action" onClick={() => lookup("email")}>Check Email</button>
          </div>
        </div>
        <div className="panel">
          <h3>SIEM Integrations</h3>
          <p>Wazuh: {wazuh?.configured ? "Configured" : wazuh?.message}</p>
          <p>Security Onion: {onion?.configured ? onion.status : onion?.message}</p>
          <p className="muted">VirusTotal: GET /api/integrations/virustotal/&#123;hash&#125;</p>
        </div>
      </div>

      {result && (
        <div className="panel">
          <h3>Lookup Result</h3>
          <pre className="code-block">{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}

      <div className="panel">
        <h3>Intel History ({intelHistory.length})</h3>
        <table>
          <thead><tr><th>Type</th><th>Query</th><th>Severity</th><th>Time</th></tr></thead>
          <tbody>
            {intelHistory.map((r) => (
              <tr key={r.id}>
                <td>{r.type}</td><td>{r.query}</td>
                <td><span className={`badge ${r.severity}`}>{r.severity}</span></td>
                <td>{r.created_at ? new Date(r.created_at).toLocaleString() : ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
