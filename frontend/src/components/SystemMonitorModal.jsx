import { useState } from "react";
import { Icon } from "./ui/Icons";
import HealthAlertPanel from "./HealthAlertPanel";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell,
  Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const COLORS = { cpu: "#06b6d4", ram: "#8b5cf6", disk: "#22c55e", read: "#f97316", write: "#ef4444", sent: "#3b82f6", recv: "#06b6d4" };
const tip = { background: "#0f1629", border: "1px solid rgba(99,116,139,0.3)", borderRadius: 10, fontSize: 12 };

const TABS = [
  { id: "all", label: "All", icon: "dashboard" },
  { id: "overview", label: "Overview", icon: "monitor" },
  { id: "cpu", label: "CPU", icon: "cpu" },
  { id: "memory", label: "Memory", icon: "memory" },
  { id: "disk", label: "Disk", icon: "database" },
  { id: "network", label: "Network", icon: "network" },
  { id: "processes", label: "Processes", icon: "activity" },
  { id: "sensors", label: "Sensors", icon: "alert" },
];

function UsageBar({ percent, color }) {
  const c = color || (percent > 90 ? "#ef4444" : percent > 75 ? "#f59e0b" : "#06b6d4");
  return (
    <div className="monitor-bar">
      <div className="monitor-bar-fill" style={{ width: `${Math.min(100, percent || 0)}%`, background: c }} />
    </div>
  );
}

function DetailGrid({ items }) {
  return (
    <div className="detail-grid">
      {items.filter((i) => i.value != null && i.value !== "").map((item, i) => (
        <div key={i} className="detail-cell">
          <span>{item.label}</span>
          <strong className={item.cls || ""}>{item.value}</strong>
        </div>
      ))}
    </div>
  );
}

function Section({ id, title, tab, children }) {
  if (tab !== "all" && tab !== id) return null;
  return (
    <section className="modal-section" id={`section-${id}`}>
      <h3 className="modal-section-title"><Icon name={sectionIcon(id)} size={18} /> {title}</h3>
      <div className="modal-section-inner">{children}</div>
    </section>
  );
}

function sectionIcon(id) {
  const map = { overview: "monitor", cpu: "cpu", memory: "memory", disk: "database", network: "network", processes: "activity", sensors: "alert" };
  return map[id] || "chart";
}

export default function SystemMonitorModal({
  metrics: m, chartData, liveSeries, memPie, coreData, range, paused, lastUpdate,
  onClose, onRange, onTogglePause, tab, onTab, health = { level: "ok", label: "Healthy", issues: [] },
}) {
  const [showHealth, setShowHealth] = useState(false);

  return (
    <div className="monitor-modal-overlay" onClick={onClose} role="presentation">
      <div className="monitor-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
        <div className="monitor-modal-accent" />

        <header className="monitor-modal-header">
          <div className="monitor-modal-brand">
            <div className="monitor-modal-icon"><Icon name="monitor" size={22} /></div>
            <div>
              <h2>System Monitor</h2>
              <p>{m.host.hostname} · {m.host.os} {m.host.os_release} · Uptime {m.host.uptime_human}</p>
            </div>
          </div>
          <div className="monitor-modal-actions">
            <button
              type="button"
              className={`health-badge sm clickable ${health.level}`}
              onClick={() => setShowHealth((v) => !v)}
              aria-expanded={showHealth}
              title="Click to see health details"
            >
              <span className="health-dot" />{health.label}
              <span className="health-badge-hint">{showHealth ? "▲" : "▼"}</span>
            </button>
            <div className="gf-range-bar">
              {["15m", "1h", "6h", "24h"].map((r) => (
                <button key={r} className={range === r ? "gf-range active" : "gf-range"} onClick={() => onRange(r)}>{r}</button>
              ))}
            </div>
            <button className={`gf-live-btn ${paused ? "paused" : ""}`} onClick={onTogglePause}>
              <span className="pulse-dot" />{paused ? "Paused" : "Live"}
            </button>
            {lastUpdate && <span className="gf-updated">{lastUpdate.toLocaleTimeString()}</span>}
            <button className="modal-close-btn" onClick={onClose} aria-label="Close">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
          </div>
        </header>

        <nav className="modal-tabs">
          {TABS.map((t) => (
            <button key={t.id} className={tab === t.id ? "modal-tab active" : "modal-tab"} onClick={() => onTab(t.id)}>
              <Icon name={t.icon} size={14} /> {t.label}
            </button>
          ))}
        </nav>

        <div className="monitor-modal-quick">
          <div className="quick-stat"><span>CPU</span><strong style={{ color: COLORS.cpu }}>{m.cpu.percent}%</strong></div>
          <div className="quick-stat"><span>RAM</span><strong style={{ color: COLORS.ram }}>{m.memory.percent}%</strong></div>
          <div className="quick-stat"><span>Disk</span><strong style={{ color: COLORS.disk }}>{m.disk.root_percent}%</strong></div>
          <div className="quick-stat"><span>Load</span><strong>{m.cpu.load_1m}</strong></div>
          <div className="quick-stat"><span>Net ↑↓</span><strong>{m.network.io.sent_mb_s}/{m.network.io.recv_mb_s} MB/s</strong></div>
          <div className="quick-stat"><span>Procs</span><strong>{m.processes.total}</strong></div>
        </div>

        <div className="monitor-modal-body">
          {showHealth && (
            <div className="health-alert-dropdown in-modal">
              <HealthAlertPanel health={health} onClose={() => setShowHealth(false)} />
            </div>
          )}
          <Section id="overview" title="System Overview" tab={tab}>
            <DetailGrid items={[
              { label: "Hostname", value: m.host.hostname },
              { label: "OS", value: `${m.host.os} ${m.host.os_release}` },
              { label: "Architecture", value: m.host.architecture },
              { label: "Processor", value: m.host.processor },
              { label: "Boot Time", value: new Date(m.host.boot_time * 1000).toLocaleString() },
              { label: "Uptime", value: m.host.uptime_human },
              { label: "psutil Version", value: m.host.python_psutil },
              { label: "Connections", value: m.network.connection_count },
            ]} />
            <div className="monitor-chart-block">
              <h4>CPU / RAM / Disk History ({range})</h4>
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(51,65,85,0.4)" />
                  <XAxis dataKey="time" tickFormatter={(t) => new Date(t).toLocaleTimeString()} stroke="#64748b" fontSize={10} />
                  <YAxis domain={[0, 100]} stroke="#64748b" fontSize={10} />
                  <Tooltip contentStyle={tip} labelFormatter={(t) => new Date(t).toLocaleString()} />
                  <Legend />
                  <Area type="monotone" dataKey="cpu" stroke={COLORS.cpu} fill={`${COLORS.cpu}33`} strokeWidth={2} name="CPU %" />
                  <Area type="monotone" dataKey="ram" stroke={COLORS.ram} fill={`${COLORS.ram}33`} strokeWidth={2} name="RAM %" />
                  <Area type="monotone" dataKey="disk" stroke={COLORS.disk} fill={`${COLORS.disk}33`} strokeWidth={2} name="Disk %" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Section>

          <Section id="cpu" title="CPU" tab={tab}>
            <DetailGrid items={[
              { label: "Usage", value: `${m.cpu.percent}%`, cls: m.cpu.percent > 85 ? "bad" : "" },
              { label: "Logical / Physical Cores", value: `${m.cpu.cores_logical} / ${m.cpu.cores_physical}` },
              { label: "Load 1m / 5m / 15m", value: `${m.cpu.load_1m} / ${m.cpu.load_5m} / ${m.cpu.load_15m}` },
              { label: "Frequency", value: m.cpu.freq_mhz ? `${m.cpu.freq_mhz} MHz` : "—" },
              { label: "Min / Max Freq", value: m.cpu.freq_min_mhz ? `${m.cpu.freq_min_mhz} – ${m.cpu.freq_max_mhz} MHz` : "—" },
              { label: "User / System / Idle", value: `${m.cpu.times.user}% / ${m.cpu.times.system}% / ${m.cpu.times.idle}%` },
              { label: "I/O Wait", value: `${m.cpu.times.iowait}%`, cls: m.cpu.times.iowait > 10 ? "bad" : "" },
              { label: "Nice / IRQ / SoftIRQ", value: `${m.cpu.times.nice ?? 0}% / ${m.cpu.times.irq ?? 0}% / ${m.cpu.times.softirq ?? 0}%` },
              { label: "Steal", value: `${m.cpu.times.steal ?? 0}%` },
              { label: "Context Switches", value: m.cpu.stats?.ctx_switches?.toLocaleString() },
              { label: "Interrupts", value: m.cpu.stats?.interrupts?.toLocaleString() },
              { label: "Soft Interrupts", value: m.cpu.stats?.soft_interrupts?.toLocaleString() },
            ]} />
            <div className="monitor-chart-row">
              <div className="monitor-chart-block">
                <h4>Per-Core Usage</h4>
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={coreData} layout="vertical" margin={{ left: 4, right: 12 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(51,65,85,0.4)" horizontal={false} />
                    <XAxis type="number" domain={[0, 100]} stroke="#64748b" fontSize={10} />
                    <YAxis type="category" dataKey="core" stroke="#64748b" fontSize={10} width={52} />
                    <Tooltip contentStyle={tip} />
                    <Bar dataKey="usage" fill={COLORS.cpu} radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="monitor-chart-block">
                <h4>Load Average (live)</h4>
                <ResponsiveContainer width="100%" height={220}>
                  <AreaChart data={liveSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(51,65,85,0.4)" />
                    <XAxis dataKey="time" tickFormatter={(t) => new Date(t).toLocaleTimeString()} stroke="#64748b" fontSize={10} />
                    <YAxis stroke="#64748b" fontSize={10} />
                    <Tooltip contentStyle={tip} />
                    <Area type="monotone" dataKey="load" stroke="#ec4899" fill="#ec489933" strokeWidth={2} name="Load 1m" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </Section>

          <Section id="memory" title="Memory & Swap" tab={tab}>
            <DetailGrid items={[
              { label: "Total RAM", value: `${m.memory.total_gb} GB` },
              { label: "Used", value: `${m.memory.used_gb} GB (${m.memory.percent}%)` },
              { label: "Available", value: `${m.memory.available_gb} GB` },
              { label: "Free", value: `${m.memory.free_gb} GB` },
              { label: "Cached", value: `${m.memory.cached_gb} GB` },
              { label: "Buffers", value: `${m.memory.buffers_gb} GB` },
              { label: "Shared", value: `${m.memory.shared_gb} GB` },
              { label: "Active", value: m.memory.active_gb != null ? `${m.memory.active_gb} GB` : "—" },
              { label: "Inactive", value: m.memory.inactive_gb != null ? `${m.memory.inactive_gb} GB` : "—" },
              { label: "Swap Total", value: `${m.memory.swap_total_gb} GB` },
              { label: "Swap Used", value: `${m.memory.swap_used_gb} GB (${m.memory.swap_percent}%)`, cls: m.memory.swap_percent > 50 ? "bad" : "" },
              { label: "Swap Free", value: `${m.memory.swap_free_gb} GB` },
            ]} />
            <div className="monitor-chart-block">
              <h4>Memory Breakdown (GB)</h4>
              <ResponsiveContainer width="100%" height={240}>
                <PieChart>
                  <Pie data={memPie} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={55} outerRadius={90} paddingAngle={2}>
                    {memPie.map((e, i) => <Cell key={i} fill={e.color} />)}
                  </Pie>
                  <Tooltip contentStyle={tip} formatter={(v) => [`${v} GB`, ""]} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Section>

          <Section id="disk" title="Disk & Storage" tab={tab}>
            <DetailGrid items={[
              { label: "Root Used", value: `${m.disk.root_used_gb} / ${m.disk.root_total_gb} GB (${m.disk.root_percent}%)` },
              { label: "Read Speed", value: `${m.disk.io.read_mb_s ?? 0} MB/s` },
              { label: "Write Speed", value: `${m.disk.io.write_mb_s ?? 0} MB/s` },
              { label: "Total Read", value: `${m.disk.io.read_gb} GB` },
              { label: "Total Write", value: `${m.disk.io.write_gb} GB` },
              { label: "Read / Write IOPS", value: `${m.disk.io.read_iops ?? 0} / ${m.disk.io.write_iops ?? 0}` },
              { label: "Read / Write Ops", value: `${m.disk.io.read_count?.toLocaleString()} / ${m.disk.io.write_count?.toLocaleString()}` },
              { label: "Partitions", value: m.disk.partitions.length },
            ]} />
            <div className="monitor-chart-block">
              <h4>Disk I/O (MB/s)</h4>
              <ResponsiveContainer width="100%" height={200}>
                <AreaChart data={liveSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(51,65,85,0.4)" />
                  <XAxis dataKey="time" tickFormatter={(t) => new Date(t).toLocaleTimeString()} stroke="#64748b" fontSize={10} />
                  <YAxis stroke="#64748b" fontSize={10} />
                  <Tooltip contentStyle={tip} />
                  <Legend />
                  <Area type="monotone" dataKey="disk_read" stroke={COLORS.read} fill={`${COLORS.read}33`} strokeWidth={2} name="Read" />
                  <Area type="monotone" dataKey="disk_write" stroke={COLORS.write} fill={`${COLORS.write}33`} strokeWidth={2} name="Write" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
            <div className="table-wrap mt">
              <table>
                <thead><tr><th>Device</th><th>Mount</th><th>FS</th><th>Used</th><th>Total</th><th>Free</th><th>%</th><th>Bar</th></tr></thead>
                <tbody>
                  {m.disk.partitions.map((p) => (
                    <tr key={p.mountpoint} className={p.percent > 90 ? "warn-row" : ""}>
                      <td><code>{p.device}</code></td><td>{p.mountpoint}</td><td>{p.fstype}</td>
                      <td>{p.used_gb} GB</td><td>{p.total_gb} GB</td><td>{p.free_gb} GB</td>
                      <td>{p.percent}%</td><td><UsageBar percent={p.percent} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Section>

          <Section id="network" title="Network" tab={tab}>
            <DetailGrid items={[
              { label: "Sent / Recv Speed", value: `${m.network.io.sent_mb_s ?? 0} / ${m.network.io.recv_mb_s ?? 0} MB/s` },
              { label: "Sent / Recv Total", value: `${m.network.io.sent_gb} / ${m.network.io.recv_gb} GB` },
              { label: "Packets Sent / Recv", value: m.network.io.packets_sent?.toLocaleString() + " / " + m.network.io.packets_recv?.toLocaleString() },
              { label: "Pkt Sent/s / Recv/s", value: `${m.network.io.packets_sent_s} / ${m.network.io.packets_recv_s}` },
              { label: "Errors In/Out", value: `${m.network.io.errors_in} / ${m.network.io.errors_out}` },
              { label: "Drops In/Out", value: `${m.network.io.drops_in} / ${m.network.io.drops_out}` },
              { label: "Total Connections", value: m.network.connection_count },
              { label: "Listening Ports", value: m.network.listening_ports },
              ...Object.entries(m.network.connections_by_status || {}).map(([k, v]) => ({ label: `Conn ${k}`, value: v })),
            ]} />
            <div className="monitor-chart-block">
              <h4>Network I/O (MB/s)</h4>
              <ResponsiveContainer width="100%" height={200}>
                <AreaChart data={liveSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(51,65,85,0.4)" />
                  <XAxis dataKey="time" tickFormatter={(t) => new Date(t).toLocaleTimeString()} stroke="#64748b" fontSize={10} />
                  <YAxis stroke="#64748b" fontSize={10} />
                  <Tooltip contentStyle={tip} />
                  <Legend />
                  <Area type="monotone" dataKey="net_sent" stroke={COLORS.sent} fill={`${COLORS.sent}33`} strokeWidth={2} name="Sent" />
                  <Area type="monotone" dataKey="net_recv" stroke={COLORS.recv} fill={`${COLORS.recv}33`} strokeWidth={2} name="Recv" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
            <div className="table-wrap mt">
              <table>
                <thead><tr><th>Interface</th><th>Status</th><th>Speed</th><th>IP</th><th>Sent</th><th>Recv</th><th>Pkts</th><th>Err/Drop</th></tr></thead>
                <tbody>
                  {m.network.interfaces.map((n) => (
                    <tr key={n.name}>
                      <td><strong>{n.name}</strong></td>
                      <td><span className={n.is_up ? "tag ok" : "tag bad"}>{n.is_up ? "UP" : "DOWN"}</span></td>
                      <td>{n.speed_mbps ? `${n.speed_mbps} Mbps` : "—"}</td>
                      <td>{n.addresses.join(", ") || "—"}</td>
                      <td>{n.sent_mb} MB</td><td>{n.recv_mb} MB</td>
                      <td>{n.packets_sent + n.packets_recv}</td><td>{n.errors} / {n.drops}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Section>

          <Section id="processes" title="Processes" tab={tab}>
            <DetailGrid items={[
              { label: "Total Processes", value: m.processes.total },
              { label: "Running", value: m.processes.running },
              ...Object.entries(m.processes.by_status || {}).map(([k, v]) => ({
                label: k.charAt(0).toUpperCase() + k.slice(1), value: v,
              })),
            ]} />
            <div className="monitor-table-row">
              <div>
                <h4>Top by CPU</h4>
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>PID</th><th>Name</th><th>User</th><th>Status</th><th>CPU%</th><th>RAM%</th></tr></thead>
                    <tbody>
                      {m.processes.top_cpu.map((p) => (
                        <tr key={p.pid} className={p.cpu_percent > 50 ? "warn-row" : ""}>
                          <td>{p.pid}</td><td>{p.name}</td><td>{p.user}</td><td>{p.status}</td>
                          <td>{p.cpu_percent}%</td><td>{p.memory_percent}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
              <div>
                <h4>Top by Memory</h4>
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>PID</th><th>Name</th><th>User</th><th>Status</th><th>RAM%</th><th>CPU%</th></tr></thead>
                    <tbody>
                      {m.processes.top_memory.map((p) => (
                        <tr key={p.pid} className={p.memory_percent > 10 ? "warn-row" : ""}>
                          <td>{p.pid}</td><td>{p.name}</td><td>{p.user}</td><td>{p.status}</td>
                          <td>{p.memory_percent}%</td><td>{p.cpu_percent}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </Section>

          <Section id="sensors" title="Sensors, Battery & Users" tab={tab}>
            {m.sensors.temperatures.length > 0 ? (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Sensor</th><th>Current</th><th>High</th><th>Critical</th></tr></thead>
                  <tbody>
                    {m.sensors.temperatures.map((t, i) => (
                      <tr key={i} className={t.celsius > 80 ? "warn-row" : ""}>
                        <td>{t.label}</td>
                        <td className={t.celsius > 80 ? "bad" : "ok"}>{t.celsius}°C</td>
                        <td>{t.high ?? "—"}</td><td>{t.critical ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : <p className="muted empty-msg">No temperature sensors on this system.</p>}
            {m.sensors.battery && (
              <DetailGrid items={[
                { label: "Battery", value: `${m.sensors.battery.percent}%` },
                { label: "Power", value: m.sensors.battery.plugged ? "Plugged in" : "On battery" },
                { label: "Time Left", value: m.sensors.battery.secs_left ? `${Math.round(m.sensors.battery.secs_left / 60)} min` : "—" },
              ]} />
            )}
            {m.users.length > 0 && (
              <div className="table-wrap mt">
                <table>
                  <thead><tr><th>User</th><th>Terminal</th><th>Host</th><th>Started</th></tr></thead>
                  <tbody>
                    {m.users.map((u, i) => (
                      <tr key={i}><td>{u.name}</td><td>{u.terminal}</td><td>{u.host}</td><td>{u.started}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Section>
        </div>
      </div>
    </div>
  );
}
