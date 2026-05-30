import { useEffect, useRef, useState } from "react";
import { checkSystemStatus, connectLive, fetchJSON } from "./api";
import { Icon } from "./components/ui/Icons";
import Dashboard from "./components/Dashboard";
import SystemPanel from "./components/SystemPanel";
import SecurityPanel from "./components/SecurityPanel";
import ThreatPanel from "./components/ThreatPanel";
import AIAssistant from "./components/AIAssistant";
import AlertsPanel from "./components/AlertsPanel";
import IntegrationsPanel from "./components/IntegrationsPanel";
import NetworkPanel from "./components/NetworkPanel";
import LogsPanel from "./components/LogsPanel";
import SimulatorPanel from "./components/SimulatorPanel";
import DataPanel from "./components/DataPanel";
import AdvancedSecurityPanel from "./components/AdvancedSecurityPanel";
import NetworkToolsPanel from "./components/NetworkToolsPanel";
import HardwareHubPanel from "./components/HardwareHubPanel";
import ReportsPanel from "./components/ReportsPanel";
import GrafanaMonitorPanel from "./components/GrafanaMonitorPanel";

const NAV = [
  { section: "Overview" },
  { id: "dashboard", label: "Dashboard", icon: "dashboard" },
  { id: "data", label: "Data Center", icon: "database" },
  { id: "timeline", label: "Reports", icon: "calendar" },
  { section: "Monitoring" },
  { id: "sysmonitor", label: "System Monitor", icon: "monitor" },
  { id: "system", label: "System Health", icon: "cpu" },
  { id: "security", label: "Security", icon: "shield" },
  { id: "advsecurity", label: "Adv. Security", icon: "shield" },
  { id: "network", label: "Network", icon: "network" },
  { id: "nettools", label: "Net Tools", icon: "network" },
  { id: "logs", label: "Logs", icon: "file" },
  { id: "threat", label: "Threats", icon: "alert" },
  { section: "Actions" },
  { id: "simulator", label: "Simulator", icon: "zap" },
  { id: "ai", label: "AI Assistant", icon: "bot" },
  { id: "hardware", label: "Hardware", icon: "plug" },
  { id: "alerts", label: "Alerts", icon: "alert" },
  { id: "integrations", label: "Intel", icon: "link" },
];

const PAGE_TITLES = Object.fromEntries(NAV.filter((n) => n.id).map((n) => [n.id, n.label]));

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [live, setLive] = useState(null);
  const [history, setHistory] = useState([]);
  const [connected, setConnected] = useState(false);
  const [systemStatus, setSystemStatus] = useState(null);
  const [theme, setTheme] = useState(() => localStorage.getItem("cg-theme") || "dark");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const connectedRef = useRef(false);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("cg-theme", theme);
  }, [theme]);

  useEffect(() => {
    fetchJSON("/api/metrics/history?limit=500").then(setHistory).catch(() => {});
    checkSystemStatus().then(setSystemStatus).catch(() => setSystemStatus({ backend: false }));

    const ws = connectLive(
      (data) => {
        setLive(data);
        connectedRef.current = true;
        setConnected(true);
        setHistory((prev) => [...prev, {
          cpu: data.system?.cpu?.percent ?? 0,
          ram: data.system?.ram?.percent ?? 0,
          disk: data.system?.disk?.percent ?? 0,
          time: new Date().toISOString(),
        }].slice(-500));
      },
      (status) => {
        if (status === "connected") { connectedRef.current = true; setConnected(true); }
        if (status === "disconnected" || status === "error") { connectedRef.current = false; setConnected(false); }
      }
    );

    const poll = setInterval(() => {
      if (!connectedRef.current) {
        fetchJSON("/api/dashboard/live").then((d) => {
          setLive(d); connectedRef.current = true; setConnected(true);
        }).catch(() => { connectedRef.current = false; setConnected(false); });
      }
      checkSystemStatus().then(setSystemStatus).catch(() => {});
    }, 10000);

    return () => { ws.close(); clearInterval(poll); };
  }, []);

  const threat = live?.threat;
  const riskScore = threat?.risk_score ?? 0;
  const toggleTheme = () => setTheme((t) => (t === "dark" ? "light" : "dark"));

  return (
    <div className={`app-shell ${sidebarOpen ? "" : "sidebar-collapsed"}`}>
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <svg viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          </div>
          {sidebarOpen && (
            <div>
              <h1>CyberGuard AI</h1>
              <p>Security Operations Center</p>
            </div>
          )}
        </div>

        {sidebarOpen && (
          <div className={`status-pill ${connected ? "online" : "offline"}`}>
            <span className="pulse-dot" />
            {connected ? "Live Monitoring" : "Connecting..."}
          </div>
        )}

        <nav>
          {NAV.map((item, i) =>
            item.section ? (
              sidebarOpen && <div key={i} className="nav-section">{item.section}</div>
            ) : (
              <button
                key={item.id}
                className={page === item.id ? "nav active" : "nav"}
                onClick={() => setPage(item.id)}
                title={item.label}
              >
                <Icon name={item.icon} size={18} />
                {sidebarOpen && <span>{item.label}</span>}
              </button>
            )
          )}
        </nav>

        {sidebarOpen && (
          <div className="sidebar-risk">
            <div className="risk-ring" style={{ "--pct": riskScore }}>
              <span>{riskScore}</span>
            </div>
            <div>
              <small>Risk Score</small>
              <strong className={`risk-${threat?.risk_level || "low"}`}>{(threat?.risk_level || "low").toUpperCase()}</strong>
            </div>
          </div>
        )}
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-btn" onClick={() => setSidebarOpen((o) => !o)} aria-label="Toggle menu">
              <Icon name="menu" size={20} />
            </button>
            <div>
              <h2 className="page-title">{PAGE_TITLES[page] || "Dashboard"}</h2>
              <span className="breadcrumb">CyberGuard AI / {PAGE_TITLES[page]}</span>
            </div>
          </div>
          <div className="topbar-right">
            {systemStatus && (
              <div className="chip-group">
                <span className={`chip ${systemStatus.backend ? "ok" : "bad"}`}>API {systemStatus.backend ? "Online" : "Offline"}</span>
                <span className={`chip ${systemStatus.database ? "ok" : "bad"}`}>DB {systemStatus.database ? "Online" : "Offline"}</span>
                <span className="chip accent">{(systemStatus.total_records ?? 0).toLocaleString()} records</span>
              </div>
            )}
            <button className="icon-btn" onClick={toggleTheme} aria-label="Toggle theme">
              <Icon name={theme === "dark" ? "sun" : "moon"} size={18} />
            </button>
          </div>
        </header>

        <main className="content">
          {!connected && !live && (
            <div className="banner banner-warn">
              <Icon name="alert" size={20} />
              <div>
                <strong>Backend not connected</strong>
                <p>Run <code>./scripts/start.sh</code> in terminal</p>
              </div>
            </div>
          )}

          <div key={page} className="page-fade">
            {page === "dashboard" && <Dashboard live={live} history={history} />}
            {page === "data" && <DataPanel systemStatus={systemStatus} />}
            {page === "timeline" && <ReportsPanel theme={theme} setTheme={setTheme} />}
            {page === "sysmonitor" && <GrafanaMonitorPanel />}
            {page === "system" && <SystemPanel live={live} history={history} onOpenMonitor={() => setPage("sysmonitor")} />}
            {page === "security" && <SecurityPanel live={live} />}
            {page === "advsecurity" && <AdvancedSecurityPanel />}
            {page === "network" && <NetworkPanel live={live} />}
            {page === "nettools" && <NetworkToolsPanel />}
            {page === "logs" && <LogsPanel />}
            {page === "threat" && <ThreatPanel live={live} />}
            {page === "simulator" && <SimulatorPanel />}
            {page === "ai" && <AIAssistant />}
            {page === "hardware" && <HardwareHubPanel />}
            {page === "alerts" && <AlertsPanel live={live} />}
            {page === "integrations" && <IntegrationsPanel />}
          </div>
        </main>
      </div>
    </div>
  );
}
