import { useEffect, useRef, useState } from "react";
import { fetchJSON, postJSON } from "../api";

export default function NetworkToolsPanel() {
  const [tab, setTab] = useState("n1");
  const [result, setResult] = useState(null);
  const [geo, setGeo] = useState([]);
  const [wifi, setWifi] = useState([]);
  const [blocked, setBlocked] = useState([]);
  const [packets, setPackets] = useState([]);
  const [bandwidth, setBandwidth] = useState([]);
  const [topology, setTopology] = useState(null);
  const [blockIp, setBlockIp] = useState("185.220.101.45");
  const graphRef = useRef();

  const load = () => {
    fetchJSON("/api/ext/geoip/history").then(setGeo).catch(() => {});
    fetchJSON("/api/ext/wifi").then(setWifi).catch(() => {});
    fetchJSON("/api/ext/blocked").then(setBlocked).catch(() => {});
    fetchJSON("/api/ext/packets").then(setPackets).catch(() => {});
    fetchJSON("/api/ext/bandwidth").then(setBandwidth).catch(() => {});
    fetchJSON("/api/ext/topology").then(setTopology).catch(() => {});
  };
  useEffect(load, []);

  async function act(path, method = "GET", body = null) {
    try {
      const r = method === "POST" ? await postJSON(path, body || {}) : await fetchJSON(path);
      setResult(r);
      load();
    } catch (e) { setResult({ error: String(e) }); }
  }

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div><span className="eyebrow">N1 – N5 + D4</span><h2>Network Tools</h2>
          <p>Packet capture, GeoIP map, bandwidth, Wi-Fi scan, firewall block, topology.</p></div>
      </header>
      <div className="tab-bar">
        {["n1 Packets", "n2 GeoIP", "n3 Bandwidth", "n4 Wi-Fi", "n5 Block IP", "d4 Topology"].map((t) => (
          <button key={t} className={tab === t.split(" ")[0] ? "tab active" : "tab"} onClick={() => setTab(t.split(" ")[0])}>{t}</button>
        ))}
      </div>

      {tab === "n1" && (
        <div className="panel glass">
          <button className="btn-action" onClick={() => act("/api/ext/packets/capture", "POST")}>Capture Packets</button>
          <table className="mt"><thead><tr><th>Src</th><th>Dst</th><th>Proto</th><th>Info</th></tr></thead>
            <tbody>{packets.slice(0, 15).map((p) => <tr key={p.id}><td>{p.src}</td><td>{p.dst}</td><td>{p.protocol}</td><td>{p.info?.slice(0, 40)}</td></tr>)}</tbody></table>
        </div>
      )}
      {tab === "n2" && (
        <div className="panel glass">
          <button className="btn-action" onClick={() => act("/api/ext/geoip")}>Geolocate Attacker IPs</button>
          <div className="geo-grid mt">
            {geo.map((g) => (
              <div key={g.id} className="geo-card">
                <strong>{g.ip}</strong>
                <span>{g.city}, {g.country}</span>
                <small>{g.lat?.toFixed(2)}, {g.lon?.toFixed(2)}</small>
              </div>
            ))}
          </div>
        </div>
      )}
      {tab === "n3" && (
        <div className="panel glass">
          <table><thead><tr><th>Process</th><th>PID</th><th>Write MB</th><th>Action</th></tr></thead>
            <tbody>{bandwidth.map((b) => (
              <tr key={b.pid}><td>{b.name}</td><td>{b.pid}</td><td>{b.write_mb}</td>
                <td><button className="btn-action" style={{ padding: "0.3rem 0.6rem", fontSize: "0.75rem" }}
                  onClick={() => act(`/api/ext/bandwidth/limit/${b.pid}`, "POST")}>Limit</button></td></tr>
            ))}</tbody></table>
        </div>
      )}
      {tab === "n4" && (
        <div className="panel glass">
          <button className="btn-action" onClick={() => act("/api/ext/wifi/scan", "POST")}>Scan Wi-Fi</button>
          <table className="mt"><thead><tr><th>SSID</th><th>Security</th><th>Signal</th><th>Risk</th></tr></thead>
            <tbody>{wifi.slice(0, 10).map((w) => <tr key={w.id} className={w.risk === "high" ? "warn-row" : ""}>
              <td>{w.ssid}</td><td>{w.security}</td><td>{w.signal}%</td><td>{w.risk}</td></tr>)}</tbody></table>
        </div>
      )}
      {tab === "n5" && (
        <div className="panel glass">
          <div className="actions-row">
            <input value={blockIp} onChange={(e) => setBlockIp(e.target.value)} placeholder="IP to block" />
            <button className="btn-action danger" onClick={() => act("/api/ext/block", "POST", { ip: blockIp })}>Block IP</button>
          </div>
          <table className="mt"><thead><tr><th>Blocked IP</th><th>Reason</th></tr></thead>
            <tbody>{blocked.map((b) => <tr key={b.id}><td>{b.ip}</td><td>{b.reason}</td></tr>)}</tbody></table>
        </div>
      )}
      {tab === "d4" && topology && (
        <div className="panel glass">
          <h3>Network Topology ({topology.nodes?.length} nodes, {topology.links?.length} links)</h3>
          <div className="topology-viz">
            <div className="topo-center">{topology.nodes?.[0]?.name}</div>
            <div className="topo-spokes">
              {(topology.nodes || []).slice(1, 12).map((n) => (
                <div key={n.id} className="topo-node">{n.name?.slice(0, 15)}</div>
              ))}
            </div>
          </div>
          <button className="btn-action mt" onClick={load}>Refresh Topology</button>
        </div>
      )}
      {result && <div className="panel glass"><pre className="code-block">{JSON.stringify(result, null, 2)}</pre></div>}
    </div>
  );
}
