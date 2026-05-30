# CyberGuard AI

**Personal Cybersecurity Assistant** — a full-stack Security Operations Center (SOC) for your own machine.

Not a ChatGPT wrapper. CyberGuard AI collects **real system telemetry**, runs **security analysis**, scores **threats**, and uses **Ollama + Llama 3** with live context — plus optional **USB hardware attack detection**.

---

## Why This Project Stands Out (Final Year / Recruiter)

| Typical Project | CyberGuard AI |
|-----------------|---------------|
| Chatbot UI + OpenAI API | Real CPU/RAM/disk monitoring via `psutil` |
| Static security tips | Parses auth logs for failed SSH attempts |
| Mock dashboard | Live WebSocket dashboard with Recharts |
| No hardware | **Smart USB Attack Detector** (pyudev) |
| Single Python script | FastAPI + React + PostgreSQL + Docker |

**Unique angle:** AI + Cybersecurity + **Hardware** — USB insert → risk scoring → dashboard alert.

---

## Architecture

```
┌─────────────────┐     WebSocket      ┌──────────────────┐
│  React Dashboard │◄──────────────────►│  FastAPI Backend  │
│  (Vite + Recharts)│     REST API      │  Threat Engine    │
└─────────────────┘                    └────────┬─────────┘
                                               │
                    ┌──────────────────────────┼──────────────────────────┐
                    ▼                          ▼                          ▼
             PostgreSQL                  Ollama (Llama 3)           USB Monitor
             (metrics, alerts)           AI analysis               (hardware/)
```

### Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React, Vite, Recharts |
| Backend | FastAPI, WebSocket |
| Database | PostgreSQL |
| AI | Ollama + Llama 3 |
| Monitoring | psutil, journalctl/auth.log |
| Hardware | pyudev (USB detection) |
| Deploy | Docker Compose |

### Advanced Integrations (Optional)

- Wazuh SIEM
- Security Onion
- VirusTotal API
- Telegram / Email alerts
- Grafana (connect to PostgreSQL `system_metrics` table)

---

## Features (A–F Full Build)

| Option | Feature | Description |
|--------|---------|-------------|
| **A** | Demo Data Seeder | 30 days — 2880+ metrics, 500 events, 2000 logs, 800 network records |
| **B** | Log Ingestion | auth.log, syslog, journalctl live parsing |
| **C** | Attack Simulator | 7 attack types — brute force, port scan, BadUSB, malware, exfil, camera, GPIO |
| **D** | Threat Intel | AbuseIPDB, CVE lookup, HIBP, VirusTotal, Wazuh, Security Onion |
| **E** | Network Monitor | Connections, bandwidth, DNS, suspicious traffic, process I/O |
| **F** | Hardware Security | USB monitor, camera motion (OpenCV), GPIO door sensors (Raspberry Pi) |

### Seed Demo Data

```bash
cd backend && source venv/bin/activate
python ../scripts/seed_data.py --clear 30
```

Or from dashboard: **Data Center → Seed 30 Days**

### Hardware Monitors

```bash
python hardware/usb_monitor.py
python hardware/camera_monitor.py        # or --simulate
python hardware/gpio_monitor.py --simulate  # use --pin 17 on Raspberry Pi
```

## Features

### 1. System Health Monitoring
- CPU usage, cores, load average
- RAM used/total
- Disk usage
- Real-time charts

### 2. Security Monitoring
- Failed SSH login attempts (journalctl / auth.log)
- Open listening ports + process mapping
- Top running processes
- Firewall status (UFW / nftables / iptables)

### 3. Threat Detection Engine
- Aggregates all signals into **risk score 0–100**
- Risk levels: low / medium / high / critical
- Auto-generates alerts when score ≥ 45

### 4. AI Security Assistant
- Questions about your **actual system state**
- Automated log/context analysis
- Uses Ollama + Llama 3 when available
- Rule-based fallback when Ollama is offline

### 5. Smart USB Attack Detector (Hardware)
- Detects USB insert/remove on Linux
- Scores unknown/suspicious devices
- Posts events to backend → dashboard alerts

### 6. Dashboard
- Live WebSocket updates
- Security status overview
- Alert feed
- 8-panel navigation

---

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Docker (for PostgreSQL)
- Ollama (optional, for AI): `ollama pull llama3`

### 1. Clone & configure

```bash
cp .env.example .env
# Edit .env if needed
```

### 2. Start PostgreSQL

```bash
docker compose up -d db
```

### 3. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

### 5. USB Hardware Monitor (optional)

```bash
pip install pyudev httpx
python hardware/usb_monitor.py --backend http://localhost:8000
```

Or use the setup script:

```bash
chmod +x scripts/start.sh
./scripts/start.sh
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Service health |
| GET | `/api/metrics/current` | Live CPU/RAM/disk |
| GET | `/api/metrics/history` | Historical metrics |
| GET | `/api/security/overview` | Full security snapshot |
| GET | `/api/security/failed-logins` | SSH brute-force attempts |
| GET | `/api/security/ports` | Open ports |
| GET | `/api/security/processes` | Running processes |
| GET | `/api/security/firewall` | Firewall status |
| GET | `/api/threat/score` | Current risk score |
| POST | `/api/ai/chat` | AI assistant |
| POST | `/api/ai/analyze-logs` | Automated analysis |
| GET | `/api/alerts` | Alert history |
| GET/POST | `/api/usb/events` | USB hardware events |
| WS | `/ws/live` | Real-time dashboard feed |

Full docs: **http://localhost:8000/docs**

---

## Project Structure

```
project/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI + WebSocket
│   │   ├── api/routes.py        # REST endpoints
│   │   ├── services/
│   │   │   ├── system_monitor.py
│   │   │   ├── security_monitor.py
│   │   │   ├── threat_engine.py
│   │   │   ├── ai_assistant.py
│   │   │   ├── monitor_worker.py
│   │   │   ├── alert_service.py
│   │   │   └── integrations.py
│   │   └── models/tables.py     # PostgreSQL models
│   └── requirements.txt
├── frontend/                    # React dashboard
├── hardware/
│   └── usb_monitor.py           # USB attack detector
├── docker-compose.yml
└── README.md
```

---

## Final Year Demo Script

1. Show dashboard with live CPU/RAM charts
2. Open Security Monitor → failed logins, open ports, firewall
3. Trigger threat score explanation on Threat Detection page
4. Ask AI: *"Analyze my current security posture"*
5. Plug a USB device → run `usb_monitor.py` → show alert on USB panel
6. Mention Wazuh/VirusTotal/Grafana as production extensions

---

## License

MIT — for educational and personal use.
