import { useEffect, useState } from "react";
import { fetchJSON, postJSON } from "../api";

export default function SimulatorPanel() {
  const [attacks, setAttacks] = useState([]);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchJSON("/api/simulator/attacks").then((r) => setAttacks(r.available || [])).catch(() => {});
  }, []);

  async function run(attackType) {
    setLoading(true);
    setResult(null);
    try {
      const r = await postJSON("/api/simulator/run", { attack_type: attackType });
      setResult(r);
    } catch (e) {
      setResult({ error: String(e) });
    }
    setLoading(false);
  }

  return (
    <div>
      <header className="page-header">
        <h2>Attack Simulator</h2>
        <p>Trigger simulated attacks for live demo — data goes to DB and dashboard.</p>
      </header>

      <div className="sim-grid">
        {attacks.map((a) => (
          <div key={a.id} className={`sim-card ${a.severity}`}>
            <h3>{a.title}</h3>
            <span className={`badge ${a.severity}`}>{a.severity}</span>
            <button className="btn-action danger" onClick={() => run(a.id)} disabled={loading}>
              Simulate
            </button>
          </div>
        ))}
      </div>

      {result && (
        <div className="panel">
          <h3>Simulation Result</h3>
          {result.error ? (
            <p className="bad">{result.error}</p>
          ) : (
            <>
              <p>Attack: <strong>{result.attack_type}</strong> | Risk: <strong>{result.risk_score}/100</strong></p>
              <pre className="code-block">{JSON.stringify(result.created, null, 2)}</pre>
            </>
          )}
        </div>
      )}
    </div>
  );
}
