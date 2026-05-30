import { useEffect, useState } from "react";
import { fetchJSON } from "../api";
import { Icon } from "./ui/Icons";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

function Gauge({ score, level }) {
  const color = level === "critical" ? "#ef4444" : level === "high" ? "#f97316" : level === "medium" ? "#eab308" : "#22c55e";
  return (
    <div className="gauge">
      <svg viewBox="0 0 120 70">
        <path d="M10 60 A50 50 0 0 1 110 60" fill="none" stroke="rgba(100,116,139,0.25)" strokeWidth="10" />
        <path d="M10 60 A50 50 0 0 1 110 60" fill="none" stroke={color} strokeWidth="10"
          strokeDasharray={`${(score / 100) * 157} 157`} strokeLinecap="round" />
      </svg>
      <div className="gauge-label"><strong className={`risk-${level || "low"}`}>{score}</strong><span>{level?.toUpperCase()}</span></div>
    </div>
  );
}

function MetricCard({ title, value, sub, alert, icon }) {
  return (
    <div className={`metric-card ${alert ? "alert" : ""}`}>
      <span className="metric-label"><Icon name={icon} size={14} /> {title}</span>
      <strong>{value}</strong>
      <small>{sub}</small>
    </div>
  );
}

export default function Dashboard({ live, history }) {
  const [stats, setStats] = useState(null);
  const sys = live?.system;
  const sec = live?.security;
  const net = live?.network;
  const threat = live?.threat;

  useEffect(() => {
    fetchJSON("/api/data/stats").then(setStats).catch(() => {});
  }, [live?.data_stats]);

  const ds = stats || live?.data_stats || {};
  const totalRecords = Object.values(ds).reduce((a, b) => a + (Number(b) || 0), 0);

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">Live SOC</span>
          <h2>Security Operations Dashboard</h2>
          <p>Real-time system health, security posture, and threat intelligence.</p>
        </div>
        <div className="hero-stat">
          <span>Total DB Records</span>
          <strong>{totalRecords > 0 ? totalRecords.toLocaleString() : "—"}</strong>
        </div>
      </header>

      <div className="grid-4">
        <MetricCard icon="chart" title="Metrics" value={(ds.metrics ?? 0).toLocaleString()} sub="Historical data points" />
        <MetricCard icon="lock" title="Events" value={(ds.security_events ?? 0).toLocaleString()} sub="Security incidents" alert={ds.security_events > 100} />
        <MetricCard icon="globe" title="Network" value={(ds.network ?? 0).toLocaleString()} sub="Connection logs" alert={net?.suspicious_count > 0} />
        <MetricCard icon="bell" title="Alerts" value={(ds.alerts ?? 0).toLocaleString()} sub="All categories" />
      </div>

      <div className="grid-4">
        <MetricCard icon="cpu" title="CPU" value={`${sys?.cpu?.percent ?? "--"}%`} sub={`${sys?.cpu?.cores ?? 0} cores`} alert={sys?.cpu?.percent > 85} />
        <MetricCard icon="memory" title="RAM" value={`${sys?.ram?.percent ?? "--"}%`} sub={`${sys?.ram?.used_gb ?? 0} GB used`} alert={sys?.ram?.percent > 85} />
        <MetricCard icon="key" title="Failed Logins" value={sec?.failed_login_count ?? 0} sub={`${sec?.unique_attacker_ips ?? 0} attacker IPs`} alert={sec?.failed_login_count > 0} />
        <MetricCard icon="alert" title="Suspicious Net" value={net?.suspicious_count ?? 0} sub={`of ${net?.connection_count ?? 0} connections`} alert={net?.suspicious_count > 0} />
      </div>

      <div className="grid-2">
        <div className="panel glass">
          <h3><Icon name="activity" size={16} /> Live Resource Monitor</h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={history}>
              <defs>
                <linearGradient id="cpuGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#06b6d4" stopOpacity={0.3} />
                  <stop offset="100%" stopColor="#06b6d4" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(51,65,85,0.5)" />
              <XAxis dataKey="time" tickFormatter={(t) => new Date(t).toLocaleTimeString()} stroke="#64748b" fontSize={11} />
              <YAxis domain={[0, 100]} stroke="#64748b" fontSize={11} />
              <Tooltip contentStyle={{ background: "#0f1629", border: "1px solid rgba(99,116,139,0.3)", borderRadius: 10 }} />
              <Area type="monotone" dataKey="cpu" stroke="#06b6d4" strokeWidth={2} fill="url(#cpuGrad)" name="CPU %" />
              <Area type="monotone" dataKey="ram" stroke="#8b5cf6" strokeWidth={2} fill="#8b5cf622" name="RAM %" />
              <Area type="monotone" dataKey="disk" stroke="#22c55e" strokeWidth={2} fill="#22c55e22" name="Disk %" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div className="panel glass">
          <h3><Icon name="shield" size={16} /> Threat Risk Score</h3>
          <div className="threat-box">
            <Gauge score={threat?.risk_score ?? 0} level={threat?.risk_level ?? "low"} />
            <ul>
              {(threat?.factors ?? []).length
                ? threat.factors.map((f, i) => <li key={i}>• {f.factor}: +{f.points}</li>)
                : <li className="ok"><Icon name="check" size={14} /> No active threats detected</li>}
            </ul>
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="panel glass">
          <h3><Icon name="bell" size={16} /> Recent Alerts</h3>
          <div className="alert-list">
            {(live?.alerts ?? []).slice(0, 5).map((a) => (
              <div key={a.id} className={`alert-item ${a.severity}`}>
                <div className="alert-head">
                  <strong>{a.title}</strong>
                  <span className={`badge ${a.severity}`}>{a.severity}</span>
                </div>
                <p>{a.message}</p>
              </div>
            ))}
            {!live?.alerts?.length && <p className="muted empty-msg">No alerts yet.</p>}
          </div>
        </div>
        <div className="panel glass">
          <h3><Icon name="database" size={16} /> Data Summary</h3>
          <ul className="status-list">
            <li><span>Logs</span><strong>{(ds.logs ?? 0).toLocaleString()}</strong></li>
            <li><span>USB Events</span><strong>{(ds.usb ?? 0).toLocaleString()}</strong></li>
            <li><span>Hardware</span><strong>{(ds.hardware ?? 0).toLocaleString()}</strong></li>
            <li><span>Threat Snapshots</span><strong>{(ds.threat_snapshots ?? 0).toLocaleString()}</strong></li>
            <li><span>Threat Intel</span><strong>{(ds.threat_intel ?? 0).toLocaleString()}</strong></li>
          </ul>
        </div>
      </div>
    </div>
  );
}
