import { useEffect, useState } from "react";
import { fetchJSON } from "../api";
import { Icon } from "./ui/Icons";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function NetworkPanel({ live }) {
  const [history, setHistory] = useState([]);
  const net = live?.network;

  useEffect(() => {
    fetchJSON("/api/network/history?limit=100").then(setHistory).catch(() => {});
  }, [net?.connection_count]);

  const ioData = (net?.top_io_processes ?? []).slice(0, 8).map((p) => ({
    name: p.name?.slice(0, 12) || "unknown",
    sent: Math.round((p.write_bytes || 0) / 1024),
    recv: Math.round((p.read_bytes || 0) / 1024),
  }));

  const suspKeys = new Set((net?.suspicious ?? []).map((c) => `${c.local}|${c.remote}`));
  const isSuspicious = (c) => suspKeys.has(`${c.local}|${c.remote}`);

  return (
    <div>
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">Live traffic</span>
          <h2>Network Monitor</h2>
          <p>Active connections, bandwidth, DNS queries, suspicious traffic.</p>
        </div>
        <div className="hero-stat">
          <span>Active Connections</span>
          <strong>{net?.connection_count ?? 0}</strong>
        </div>
      </header>

      <div className="grid-4">
        <div className="metric-card"><span className="metric-label"><Icon name="network" size={14} /> Connections</span><strong>{net?.connection_count ?? 0}</strong></div>
        <div className={`metric-card ${net?.suspicious_count > 0 ? "alert" : ""}`}><span className="metric-label"><Icon name="alert" size={14} /> Suspicious</span><strong>{net?.suspicious_count ?? 0}</strong></div>
        <div className="metric-card"><span className="metric-label"><Icon name="activity" size={14} /> Sent/s</span><strong>{net?.bandwidth_delta?.sent_per_sec ?? 0}</strong></div>
        <div className="metric-card"><span className="metric-label"><Icon name="activity" size={14} /> Recv/s</span><strong>{net?.bandwidth_delta?.recv_per_sec ?? 0}</strong></div>
      </div>

      <div className="grid-2">
        <div className="panel glass">
          <h3><Icon name="globe" size={16} /> Active Connections</h3>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Local</th><th>Remote</th><th>Process</th><th>Status</th></tr></thead>
              <tbody>
                {(net?.connections ?? []).slice(0, 15).map((c, i) => (
                  <tr key={i} className={isSuspicious(c) ? "warn-row" : ""}>
                    <td>{c.local}</td><td>{c.remote}</td><td>{c.process}</td><td>{c.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="panel glass">
          <h3><Icon name="alert" size={16} /> Suspicious Connections</h3>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Local</th><th>Remote</th><th>Process</th></tr></thead>
              <tbody>
                {(net?.suspicious ?? []).map((c, i) => (
                  <tr key={i} className="warn-row"><td>{c.local}</td><td>{c.remote}</td><td>{c.process}</td></tr>
                ))}
                {!net?.suspicious?.length && <tr><td colSpan={3} className="muted">None detected</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="panel glass">
          <h3><Icon name="chart" size={16} /> Process I/O (KB)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={ioData}>
              <XAxis dataKey="name" stroke="#64748b" fontSize={10} />
              <YAxis stroke="#64748b" />
              <Tooltip contentStyle={{ background: "#0f1629", border: "1px solid rgba(99,116,139,0.3)", borderRadius: 10 }} />
              <Bar dataKey="sent" fill="#ef4444" name="Write KB" radius={[4, 4, 0, 0]} />
              <Bar dataKey="recv" fill="#06b6d4" name="Read KB" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="panel glass">
          <h3><Icon name="globe" size={16} /> DNS Queries</h3>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Domain</th><th>Suspicious</th></tr></thead>
              <tbody>
                {(net?.dns_queries ?? []).map((q, i) => (
                  <tr key={i} className={q.suspicious ? "warn-row" : ""}>
                    <td>{q.domain}</td><td>{q.suspicious ? <span className="tag bad">Yes</span> : <span className="tag ok">No</span>}</td>
                  </tr>
                ))}
                {!net?.dns_queries?.length && <tr><td colSpan={2} className="muted">No DNS log data</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
