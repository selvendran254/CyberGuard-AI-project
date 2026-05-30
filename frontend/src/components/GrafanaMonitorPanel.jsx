import { useCallback, useEffect, useMemo, useState } from "react";
import { fetchJSON } from "../api";
import { Icon } from "./ui/Icons";
import SystemMonitorModal from "./SystemMonitorModal";
import HealthAlertPanel from "./HealthAlertPanel";
import { analyzeSystemHealth } from "../utils/systemHealth";
import { Area, AreaChart, ResponsiveContainer } from "recharts";

const RANGES = [
  { id: "15m", limit: 90 }, { id: "1h", limit: 360 },
  { id: "6h", limit: 500 }, { id: "24h", limit: 500 },
];

const COLORS = { cpu: "#06b6d4", ram: "#8b5cf6", disk: "#22c55e" };

function RingGauge({ label, value, color }) {
  return (
    <div className="ring-gauge-wrap">
      <div className="ring-gauge" style={{ "--pct": value, "--color": color }}>
        <div className="ring-gauge-inner">
          <strong>{value}%</strong>
        </div>
      </div>
      <span className="ring-gauge-label">{label}</span>
    </div>
  );
}

function MiniStat({ icon, label, value, percent, color, alert }) {
  return (
    <div className={`sys-mini-stat ${alert ? "alert" : ""}`}>
      <div className="sys-mini-icon"><Icon name={icon} size={14} /></div>
      <div className="sys-mini-body">
        <div className="sys-mini-top">
          <span>{label}</span>
          <strong style={{ color: alert ? "#ef4444" : color }}>{value}</strong>
        </div>
        {percent != null && (
          <div className="monitor-bar">
            <div className="monitor-bar-fill" style={{ width: `${Math.min(100, percent)}%`, background: color }} />
          </div>
        )}
      </div>
    </div>
  );
}

export default function GrafanaMonitorPanel() {
  const [metrics, setMetrics] = useState(null);
  const [history, setHistory] = useState([]);
  const [liveSeries, setLiveSeries] = useState([]);
  const [range, setRange] = useState("1h");
  const [paused, setPaused] = useState(false);
  const [loading, setLoading] = useState(true);
  const [lastUpdate, setLastUpdate] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState("all");
  const [showWarnings, setShowWarnings] = useState(false);

  const loadHistory = useCallback(async (r) => {
    const cfg = RANGES.find((x) => x.id === r) || RANGES[1];
    try { setHistory(await fetchJSON(`/api/metrics/history?limit=${cfg.limit}`)); }
    catch { setHistory([]); }
  }, []);

  const pollDetailed = useCallback(async () => {
    try {
      const d = await fetchJSON("/api/metrics/detailed");
      setMetrics(d);
      setLastUpdate(new Date());
      setLiveSeries((prev) => [...prev, {
        time: new Date().toISOString(),
        cpu: d.cpu.percent, ram: d.memory.percent, disk: d.disk.root_percent,
        load: d.cpu.load_1m,
        disk_read: d.disk.io.read_mb_s ?? 0, disk_write: d.disk.io.write_mb_s ?? 0,
        net_sent: d.network.io.sent_mb_s ?? 0, net_recv: d.network.io.recv_mb_s ?? 0,
      }].slice(-180));
      setLoading(false);
    } catch { setLoading(false); }
  }, []);

  useEffect(() => { loadHistory(range); pollDetailed(); }, [range, loadHistory, pollDetailed]);
  useEffect(() => {
    if (paused) return;
    const id = setInterval(pollDetailed, 3000);
    return () => clearInterval(id);
  }, [paused, pollDetailed]);

  useEffect(() => {
    if (!modalOpen) return;
    const onKey = (e) => { if (e.key === "Escape") setModalOpen(false); };
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKey);
    return () => { document.body.style.overflow = ""; window.removeEventListener("keydown", onKey); };
  }, [modalOpen]);

  const chartData = useMemo(() => {
    const hist = history.map((h) => ({ ...h }));
    const live = liveSeries.slice(-60);
    if (!hist.length) return live;
    const last = hist[hist.length - 1]?.time;
    return [...hist, ...(last ? live.filter((p) => new Date(p.time) > new Date(last)) : live)];
  }, [history, liveSeries]);

  const memPie = useMemo(() => {
    if (!metrics) return [];
    const m = metrics.memory;
    const free = Math.max(0, m.total_gb - m.used_gb - (m.cached_gb || 0) - (m.buffers_gb || 0));
    return [
      { name: "Used", value: m.used_gb, color: COLORS.ram },
      { name: "Cached", value: m.cached_gb || 0, color: COLORS.cpu },
      { name: "Buffers", value: m.buffers_gb || 0, color: COLORS.disk },
      { name: "Free", value: free, color: "#334155" },
    ].filter((x) => x.value > 0.01);
  }, [metrics]);

  const coreData = useMemo(
    () => (metrics?.cpu?.per_core ?? []).map((v, i) => ({ core: `Core ${i}`, usage: v })),
    [metrics]
  );

  const sparkData = liveSeries.slice(-30);
  const m = metrics;
  const health = useMemo(() => analyzeSystemHealth(m), [m]);

  return (
    <div className="grafana-monitor">
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">Real-time psutil monitoring</span>
          <h2>System Monitor</h2>
          <p>Live system health — click the card to open full metrics window.</p>
        </div>
        {m && (
          <button
            type="button"
            className={`health-badge clickable ${health.level}`}
            onClick={() => setShowWarnings((v) => !v)}
            aria-expanded={showWarnings}
            title={health.level !== "ok" ? "Click to see warning details" : health.summary}
          >
            <span className="health-dot" />
            {health.label}
            {health.level !== "ok" && (
              <span className="health-badge-hint">{showWarnings ? "▲ hide" : "▼ details"}</span>
            )}
          </button>
        )}
      </header>

      {showWarnings && m && (
        <div className="health-alert-dropdown">
          <HealthAlertPanel health={health} compact onClose={() => setShowWarnings(false)} />
        </div>
      )}

      {loading && !m && <div className="sys-single-box skeleton" style={{ height: 280 }} />}

      {m && (
        <button type="button" className={`sys-single-box health-${health.level}`} onClick={() => setModalOpen(true)}>
          <div className="sys-box-glow" />

          <div className="sys-box-top">
            <div className="sys-box-icon"><Icon name="monitor" size={30} /></div>
            <div className="sys-box-title">
              <h3>System Health Monitor</h3>
              <p>{m.host.hostname} · {m.host.os} {m.host.os_release} · {m.host.architecture}</p>
              <p className="sys-box-sub">Uptime {m.host.uptime_human} · Boot {new Date(m.host.boot_time * 1000).toLocaleDateString()}</p>
            </div>
            <div className="sys-box-live">
              <span className="pulse-dot" />
              Live · {lastUpdate?.toLocaleTimeString()}
            </div>
          </div>

          <div className="sys-box-visual">
            <div className="sys-rings">
              <RingGauge label="CPU" value={m.cpu.percent} color={COLORS.cpu} />
              <RingGauge label="Memory" value={m.memory.percent} color={COLORS.ram} />
              <RingGauge label="Disk" value={m.disk.root_percent} color={COLORS.disk} />
            </div>
            <div className="sys-sparkline">
              <div className="sys-sparkline-head">
                <span>Live Trend</span>
                <span className="sys-spark-legend">
                  <i style={{ background: COLORS.cpu }} /> CPU
                  <i style={{ background: COLORS.ram }} /> RAM
                </span>
              </div>
              <ResponsiveContainer width="100%" height={90}>
                <AreaChart data={sparkData}>
                  <Area type="monotone" dataKey="cpu" stroke={COLORS.cpu} fill={`${COLORS.cpu}22`} strokeWidth={2} dot={false} />
                  <Area type="monotone" dataKey="ram" stroke={COLORS.ram} fill={`${COLORS.ram}22`} strokeWidth={2} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="sys-mini-grid">
            <MiniStat icon="cpu" label="Load 1m" value={m.cpu.load_1m} color="#ec4899" />
            <MiniStat icon="memory" label="Swap" value={`${m.memory.swap_percent}%`} percent={m.memory.swap_percent} color="#f59e0b" alert={m.memory.swap_percent > 50} />
            <MiniStat icon="network" label="Net ↑" value={`${m.network.io.sent_mb_s ?? 0} MB/s`} color="#3b82f6" />
            <MiniStat icon="network" label="Net ↓" value={`${m.network.io.recv_mb_s ?? 0} MB/s`} color="#06b6d4" />
            <MiniStat icon="activity" label="Processes" value={m.processes.total} color="#14b8a6" />
            <MiniStat icon="globe" label="Connections" value={m.network.connection_count} color="#a78bfa" />
            <MiniStat icon="database" label="Disk R/W" value={`${m.disk.io.read_mb_s ?? 0}/${m.disk.io.write_mb_s ?? 0}`} color="#f97316" />
            <MiniStat icon="cpu" label="Cores" value={m.cpu.cores_logical} color={COLORS.cpu} />
          </div>

          <div className="sys-box-chips">
            <span className="monitor-chip">RAM <strong>{m.memory.used_gb}/{m.memory.total_gb} GB</strong></span>
            <span className="monitor-chip">Freq <strong>{m.cpu.freq_mhz ?? "—"} MHz</strong></span>
            <span className="monitor-chip">Listen <strong>{m.network.listening_ports}</strong></span>
            <span className="monitor-chip">Running <strong>{m.processes.running}</strong></span>
            <span className="monitor-chip">Partitions <strong>{m.disk.partitions.length}</strong></span>
          </div>

          <div className="sys-box-footer">
            <div className="sys-box-cta">
              <Icon name="monitor" size={16} />
              <span>Open Full System Details</span>
            </div>
            <span className="sys-box-hint">Click anywhere · Esc to close window</span>
          </div>
        </button>
      )}

      {modalOpen && m && (
        <SystemMonitorModal
          metrics={m} chartData={chartData} liveSeries={liveSeries}
          memPie={memPie} coreData={coreData} range={range} paused={paused}
          lastUpdate={lastUpdate} tab={modalTab} onTab={setModalTab}
          onClose={() => setModalOpen(false)} onRange={setRange}
          onTogglePause={() => setPaused((p) => !p)} health={health}
        />
      )}
    </div>
  );
}
