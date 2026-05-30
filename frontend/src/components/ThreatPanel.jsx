import { useEffect, useState } from "react";
import { fetchJSON } from "../api";
import { Icon } from "./ui/Icons";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function ThreatPanel({ live }) {
  const [history, setHistory] = useState([]);
  const threat = live?.threat;

  useEffect(() => {
    fetchJSON("/api/threat/history?limit=30").then(setHistory).catch(() => {});
  }, [threat?.risk_score]);

  return (
    <div>
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">Risk engine</span>
          <h2>Threat Detection</h2>
          <p>Aggregates system and security signals into a unified risk score.</p>
        </div>
        <div className="hero-stat">
          <span>Risk Score</span>
          <strong className={`risk-${threat?.risk_level || "low"}`}>{threat?.risk_score ?? 0}/100</strong>
        </div>
      </header>

      <div className="panel glass threat-summary">
        <div>
          <span className="eyebrow">Current Level</span>
          <h2 className={`risk-${threat?.risk_level}`}>{threat?.risk_level?.toUpperCase() ?? "LOW"}</h2>
          <p className="muted">Score: {threat?.risk_score ?? 0} / 100</p>
        </div>
        <ul>
          {(threat?.factors ?? []).length ? (threat?.factors ?? []).map((f, i) => (
            <li key={i}><strong>{f.factor}</strong> — {f.detail} <span className="bad">(+{f.points})</span></li>
          )) : (
            <li className="ok"><Icon name="check" size={14} /> No threat factors active</li>
          )}
        </ul>
      </div>

      <div className="panel glass">
        <h3><Icon name="chart" size={16} /> Risk Score History</h3>
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={history}>
            <XAxis dataKey="time" tickFormatter={(t) => new Date(t).toLocaleTimeString()} stroke="#64748b" fontSize={11} />
            <YAxis domain={[0, 100]} stroke="#64748b" />
            <Tooltip contentStyle={{ background: "#0f1629", border: "1px solid rgba(99,116,139,0.3)", borderRadius: 10 }} />
            <Line type="monotone" dataKey="score" stroke="#ef4444" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
