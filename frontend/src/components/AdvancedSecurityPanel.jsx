import { useEffect, useState } from "react";
import { fetchJSON, postJSON } from "../api";

const TABS = [
  { id: "g1", label: "G1 File Integrity", action: () => "/api/ext/integrity/scan", method: "POST" },
  { id: "g2", label: "G2 Malware Scan", type: "upload" },
  { id: "g3", label: "G3 Password Vault", type: "vault" },
  { id: "g4", label: "G4 VPN Monitor", action: () => "/api/ext/vpn" },
  { id: "g5", label: "G5 Dark Web", type: "darkweb" },
  { id: "g6", label: "G6 Ransomware", action: () => "/api/ext/ransomware/scan", method: "POST" },
];

export default function AdvancedSecurityPanel() {
  const [tab, setTab] = useState("g1");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [integrity, setIntegrity] = useState([]);
  const [malware, setMalware] = useState([]);
  const [vault, setVault] = useState({ service: "", username: "", password: "" });
  const [email, setEmail] = useState("");
  const [vpn, setVpn] = useState(null);

  const loadLists = () => {
    fetchJSON("/api/ext/integrity").then(setIntegrity).catch(() => {});
    fetchJSON("/api/ext/malware").then(setMalware).catch(() => {});
    fetchJSON("/api/ext/vpn").then(setVpn).catch(() => {});
  };
  useEffect(loadLists, []);

  async function run(action, method = "GET", body = null) {
    setLoading(true);
    setResult(null);
    try {
      const r = method === "POST" ? await postJSON(action, body || {}) : await fetchJSON(action);
      setResult(r);
      loadLists();
    } catch (e) { setResult({ error: String(e) }); }
    setLoading(false);
  }

  async function uploadMalware(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    const fd = new FormData();
    fd.append("file", file);
    const r = await fetch("/api/ext/malware/scan", { method: "POST", body: fd });
    setResult(await r.json());
    loadLists();
    setLoading(false);
  }

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div><span className="eyebrow">G1 – G6</span><h2>Advanced Security</h2>
          <p>File integrity, malware scan, vault, VPN, dark web, ransomware detection.</p></div>
      </header>
      <div className="tab-bar">
        {TABS.map((t) => (
          <button key={t.id} className={tab === t.id ? "tab active" : "tab"} onClick={() => setTab(t.id)}>{t.label}</button>
        ))}
      </div>

      {tab === "g1" && (
        <div className="panel glass">
          <button className="btn-action" disabled={loading} onClick={() => run("/api/ext/integrity/scan", "POST")}>Scan Critical Files</button>
          <table className="mt"><thead><tr><th>File</th><th>Status</th><th>Hash</th></tr></thead>
            <tbody>{integrity.map((r) => <tr key={r.id} className={r.status !== "ok" ? "warn-row" : ""}>
              <td>{r.filepath}</td><td>{r.status}</td><td>{r.hash}</td></tr>)}</tbody></table>
        </div>
      )}
      {tab === "g2" && (
        <div className="panel glass">
          <input type="file" onChange={uploadMalware} />
          <table className="mt"><thead><tr><th>File</th><th>Verdict</th><th>Detections</th></tr></thead>
            <tbody>{malware.map((r) => <tr key={r.id} className={r.verdict !== "clean" ? "warn-row" : ""}>
              <td>{r.filename}</td><td>{r.verdict}</td><td>{r.detections}</td></tr>)}</tbody></table>
        </div>
      )}
      {tab === "g3" && (
        <div className="panel glass">
          <div className="actions-row">
            <input placeholder="Service" value={vault.service} onChange={(e) => setVault({ ...vault, service: e.target.value })} />
            <input placeholder="Username" value={vault.username} onChange={(e) => setVault({ ...vault, username: e.target.value })} />
            <input placeholder="Password" type="password" value={vault.password} onChange={(e) => setVault({ ...vault, password: e.target.value })} />
            <button className="btn-action" onClick={() => run("/api/ext/vault/add", "POST", vault)}>Save to Vault</button>
          </div>
          <p className="muted">Master password default: cyberguard2024</p>
        </div>
      )}
      {tab === "g4" && vpn && (
        <div className="panel glass">
          <div className="grid-3">
            <div className="metric-card"><span>IP</span><strong>{vpn.ip || "—"}</strong></div>
            <div className="metric-card"><span>Country</span><strong>{vpn.country || "—"}</strong></div>
            <div className="metric-card"><span>VPN/Proxy</span><strong className={vpn.vpn_or_proxy ? "ok" : "bad"}>{vpn.vpn_or_proxy ? "Yes" : "No"}</strong></div>
          </div>
          <p className="muted">{vpn.recommendation}</p>
          <button className="btn-action mt" onClick={() => run("/api/ext/vpn")}>Refresh</button>
        </div>
      )}
      {tab === "g5" && (
        <div className="panel glass actions-row">
          <input placeholder="email@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
          <button className="btn-action" onClick={() => run("/api/ext/darkweb", "POST", { email })}>Check Dark Web</button>
        </div>
      )}
      {tab === "g6" && (
        <div className="panel glass">
          <button className="btn-action" disabled={loading} onClick={() => run("/api/ext/ransomware/scan", "POST")}>Scan /tmp for Ransomware</button>
        </div>
      )}
      {result && <div className="panel glass"><pre className="code-block">{JSON.stringify(result, null, 2)}</pre></div>}
    </div>
  );
}
