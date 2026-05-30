import { useCallback, useEffect, useState } from "react";
import { fetchJSON, postJSON } from "../api";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const DATA_TYPES = [
  { key: "metrics", label: "System Metrics", icon: "📈", color: "#06b6d4", desc: "CPU, RAM, Disk history" },
  { key: "security_events", label: "Security Events", icon: "🔒", color: "#8b5cf6", desc: "Failed logins, port scans" },
  { key: "logs", label: "Log Entries", icon: "📋", color: "#22c55e", desc: "auth.log, syslog, journal" },
  { key: "network", label: "Network Records", icon: "🌐", color: "#3b82f6", desc: "Connections & bandwidth" },
  { key: "alerts", label: "Alerts", icon: "🚨", color: "#ef4444", desc: "Security notifications" },
  { key: "usb", label: "USB Events", icon: "🔌", color: "#f97316", desc: "Hardware USB detection" },
  { key: "hardware", label: "Hardware Events", icon: "📷", color: "#ec4899", desc: "Camera & GPIO sensors" },
  { key: "threat_snapshots", label: "Threat Snapshots", icon: "⚠️", color: "#eab308", desc: "Risk score history" },
  { key: "threat_intel", label: "Threat Intel", icon: "🔗", color: "#14b8a6", desc: "CVE, IP, HIBP lookups" },
];

export default function DataPanel({ systemStatus }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [seedResult, setSeedResult] = useState(null);
  const [seeding, setSeeding] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchJSON("/api/data/stats");
      setStats(data);
    } catch (e) {
      setError("Backend connect aagala. `./scripts/start.sh` run pannunga.");
      setStats(null);
    }
    setLoading(false);
  }, []);

  useEffect(() => { load(); }, [load]);

  async function seed(clear = false) {
    setSeeding(true);
    setSeedResult(null);
    try {
      const r = await postJSON("/api/data/seed", { days: 30, clear_existing: clear });
      setSeedResult({ ok: true, ...r });
      await load();
    } catch (e) {
      setSeedResult({ ok: false, error: String(e) });
    }
    setSeeding(false);
  }

  const total = stats ? Object.values(stats).reduce((a, b) => a + (Number(b) || 0), 0) : 0;
  const chartData = stats
    ? DATA_TYPES.map((d) => ({ name: d.label.split(" ")[0], count: stats[d.key] || 0, color: d.color }))
    : [];

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">Database Overview</span>
          <h2>Data Center</h2>
          <p>PostgreSQL-la store aana security data — metrics, logs, events, network.</p>
        </div>
        <div className="hero-stat">
          <span>Total Records</span>
          <strong>{loading ? "..." : total.toLocaleString()}</strong>
        </div>
      </header>

      {error && (
        <div className="panel error-banner">
          <span>⚠ {error}</span>
          <button className="btn-action" onClick={load}>Retry Connect</button>
        </div>
      )}

      {loading && (
        <div className="data-grid">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="data-card skeleton" />
          ))}
        </div>
      )}

      {!loading && stats && (
        <>
          <div className="data-grid">
            {DATA_TYPES.map((d) => (
              <div key={d.key} className="data-card" style={{ "--accent-color": d.color }}>
                <div className="data-card-top">
                  <span className="data-icon">{d.icon}</span>
                  <span className="data-count">{(stats[d.key] || 0).toLocaleString()}</span>
                </div>
                <h4>{d.label}</h4>
                <p>{d.desc}</p>
                <div className="data-bar">
                  <div className="data-bar-fill" style={{ width: `${Math.min(100, ((stats[d.key] || 0) / total) * 100 * 5)}%` }} />
                </div>
              </div>
            ))}
          </div>

          <div className="grid-2">
            <div className="panel glass">
              <h3>Data Distribution</h3>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={chartData} layout="vertical" margin={{ left: 20 }}>
                  <XAxis type="number" stroke="#64748b" fontSize={11} />
                  <YAxis type="category" dataKey="name" stroke="#64748b" fontSize={11} width={70} />
                  <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 8 }} />
                  <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                    {chartData.map((e, i) => <Cell key={i} fill={e.color} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="panel glass">
              <h3>Connection Status</h3>
              <ul className="conn-list">
                <li><span>Backend API</span><span className={systemStatus?.backend ? "tag ok" : "tag bad"}>{systemStatus?.backend ? "Connected" : "Offline"}</span></li>
                <li><span>PostgreSQL</span><span className={systemStatus?.database ? "tag ok" : "tag bad"}>{systemStatus?.database ? "Connected" : "Offline"}</span></li>
                <li><span>Total in DB</span><strong>{total.toLocaleString()}</strong></li>
                <li><span>Port</span><strong>5433</strong></li>
              </ul>

              <div className="seed-actions">
                <h4>Load Demo Data</h4>
                <p className="muted">30 days realistic security data — viva demo-ku use pannalam.</p>
                <div className="actions-row">
                  <button className="btn-action" onClick={() => seed(false)} disabled={seeding}>
                    {seeding ? "Seeding..." : "+ Append 30 Days"}
                  </button>
                  <button className="btn-action danger" onClick={() => seed(true)} disabled={seeding}>
                    Clear & Re-seed
                  </button>
                </div>
              </div>
            </div>
          </div>
        </>
      )}

      {!loading && !stats && !error && (
        <div className="panel empty-state">
          <div className="empty-icon">🗄️</div>
          <h3>No Data Yet</h3>
          <p>Database empty. Demo data seed pannunga.</p>
          <button className="btn-action" onClick={() => seed(true)} disabled={seeding}>
            Seed 30 Days Data
          </button>
        </div>
      )}

      {seedResult && (
        <div className={`panel seed-result ${seedResult.ok ? "success" : "fail"}`}>
          <h3>{seedResult.ok ? "✓ Data Seeded Successfully" : "✗ Seed Failed"}</h3>
          {seedResult.counts && (
            <div className="seed-counts">
              {Object.entries(seedResult.counts).map(([k, v]) => (
                <span key={k}>{k}: <strong>{v}</strong></span>
              ))}
            </div>
          )}
          {seedResult.error && <p className="bad">{seedResult.error}</p>}
        </div>
      )}
    </div>
  );
}
