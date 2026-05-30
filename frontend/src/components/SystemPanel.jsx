import { Icon } from "./ui/Icons";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function SystemPanel({ live, history, onOpenMonitor }) {
  const sys = live?.system;
  return (
    <div>
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">psutil monitoring</span>
          <h2>System Health</h2>
          <p>CPU, RAM, and disk usage tracked in real time.</p>
        </div>
        <div className="hero-actions">
          {onOpenMonitor && (
            <button className="btn-action" onClick={onOpenMonitor}>
              <Icon name="monitor" size={16} /> Full System Monitor
            </button>
          )}
          <div className="hero-stat">
            <span>CPU Load</span>
            <strong className={sys?.cpu?.percent > 85 ? "bad" : ""}>{sys?.cpu?.percent ?? "--"}%</strong>
          </div>
        </div>
      </header>
      <div className="grid-3">
        <div className="metric-card"><span className="metric-label"><Icon name="cpu" size={14} /> CPU</span><strong>{sys?.cpu?.percent ?? "--"}%</strong><small>{sys?.cpu?.cores ?? 0} cores</small></div>
        <div className="metric-card"><span className="metric-label"><Icon name="memory" size={14} /> RAM</span><strong>{sys?.ram?.percent ?? "--"}%</strong><small>{sys?.ram?.used_gb ?? 0} GB used</small></div>
        <div className="metric-card"><span className="metric-label"><Icon name="database" size={14} /> Disk</span><strong>{sys?.disk?.percent ?? "--"}%</strong><small>{sys?.disk?.used_gb ?? 0} GB used</small></div>
      </div>
      <div className="panel glass">
        <h3><Icon name="activity" size={16} /> Resource History</h3>
        <ResponsiveContainer width="100%" height={320}>
          <LineChart data={history}>
            <XAxis dataKey="time" tickFormatter={(t) => new Date(t).toLocaleTimeString()} stroke="#64748b" fontSize={11} />
            <YAxis domain={[0, 100]} stroke="#64748b" />
            <Tooltip contentStyle={{ background: "#0f1629", border: "1px solid rgba(99,116,139,0.3)", borderRadius: 10 }} />
            <Line type="monotone" dataKey="cpu" stroke="#06b6d4" dot={false} strokeWidth={2} name="CPU" />
            <Line type="monotone" dataKey="ram" stroke="#8b5cf6" dot={false} strokeWidth={2} name="RAM" />
            <Line type="monotone" dataKey="disk" stroke="#22c55e" dot={false} strokeWidth={2} name="Disk" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
