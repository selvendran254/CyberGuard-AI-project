import { useState } from "react";
import { postJSON } from "../api";
import { Icon } from "./ui/Icons";

const SUGGESTIONS = [
  "Analyze my current security posture",
  "Are there suspicious open ports?",
  "How many failed login attempts today?",
  "Give me prioritized security recommendations",
];

export default function AIAssistant() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  async function ask(q = question) {
    if (!q.trim()) return;
    setLoading(true);
    setMessages((m) => [...m, { role: "user", content: q }]);
    setQuestion("");
    try {
      const res = await postJSON("/api/ai/chat", { question: q });
      setMessages((m) => [...m, { role: "assistant", content: res.answer, mode: res.mode }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: "Error connecting to AI service.", mode: "error" }]);
    }
    setLoading(false);
  }

  async function analyzeLogs() {
    setLoading(true);
    try {
      const res = await postJSON("/api/ai/analyze-logs", {});
      setMessages((m) => [
        ...m,
        { role: "user", content: "[Automated log analysis requested]" },
        { role: "assistant", content: res.answer, mode: res.mode },
      ]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: "Log analysis failed.", mode: "error" }]);
    }
    setLoading(false);
  }

  return (
    <div className="page-fade">
      <header className="page-header hero-header">
        <div>
          <span className="eyebrow">Ollama + Llama 3</span>
          <h2>AI Security Assistant</h2>
          <p>Analyzes live system context — not generic chat.</p>
        </div>
      </header>

      <div className="panel glass chat">
        <div className="chat-actions">
          <button className="btn-action" onClick={analyzeLogs} disabled={loading}>
            <Icon name="file" size={16} /> Analyze Logs Now
          </button>
          {SUGGESTIONS.map((s) => (
            <button key={s} className="prompt-chip" onClick={() => ask(s)} disabled={loading}>{s}</button>
          ))}
        </div>

        <div className="chat-messages">
          {!messages.length && (
            <div className="chat-empty">
              <Icon name="bot" size={32} />
              <p>Ask about failed logins, open ports, firewall status, or USB threats.</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`bubble ${m.role}`}>
              {m.mode && <small>{m.mode === "ollama" ? "Llama 3" : m.mode === "error" ? "Error" : "Rule Engine"}</small>}
              <pre>{m.content}</pre>
            </div>
          ))}
          {loading && <div className="bubble assistant typing">Analyzing system context...</div>}
        </div>

        <div className="chat-input">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
            placeholder="Ask a security question..."
          />
          <button className="btn-action" onClick={() => ask()} disabled={loading}>Send</button>
        </div>
      </div>
    </div>
  );
}
