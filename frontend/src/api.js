const API = import.meta.env.VITE_API_URL || "";

export async function fetchJSON(path) {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function postJSON(path, body) {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}

function wsUrl() {
  if (import.meta.env.VITE_WS_URL) {
    const base = import.meta.env.VITE_WS_URL.replace(/\/$/, "");
    return `${base}/ws/live`;
  }
  if (import.meta.env.VITE_API_URL) {
    const u = new URL(import.meta.env.VITE_API_URL);
    const proto = u.protocol === "https:" ? "wss" : "ws";
    return `${proto}://${u.host}/ws/live`;
  }
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  if (import.meta.env.DEV) return `${proto}://${window.location.host}/ws/live`;
  return `${proto}://${window.location.hostname}:8000/ws/live`;
}

export function connectLive(onMessage, onStatus) {
  let ws = null;
  let timer = null;
  let closed = false;

  function connect() {
    if (closed) return;
    ws = new WebSocket(wsUrl());

    ws.onopen = () => onStatus?.("connected");
    ws.onmessage = (e) => {
      try {
        onMessage(JSON.parse(e.data));
      } catch {
        onStatus?.("error");
      }
    };
    ws.onerror = () => onStatus?.("error");
    ws.onclose = () => {
      onStatus?.("disconnected");
      if (!closed) timer = setTimeout(connect, 3000);
    };
  }

  connect();

  return {
    close() {
      closed = true;
      clearTimeout(timer);
      ws?.close();
    },
  };
}

export async function checkSystemStatus() {
  return fetchJSON("/api/system/status");
}
