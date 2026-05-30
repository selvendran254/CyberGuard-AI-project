#!/bin/bash
# CyberGuard AI — start all services and verify connections
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "╔══════════════════════════════════════╗"
echo "║       CyberGuard AI — Startup        ║"
echo "╚══════════════════════════════════════╝"

# 1. PostgreSQL
echo ""
echo "[1/4] PostgreSQL..."
if command -v docker &>/dev/null; then
  docker compose up -d db 2>/dev/null || true
  sleep 2
fi

# Test DB on port 5433
if PGPASSWORD=cyberguard psql -h localhost -p 5433 -U cyberguard -d cyberguard -c "SELECT 1" &>/dev/null; then
  echo "  ✓ Database connected (port 5433)"
else
  echo "  ✗ Database NOT connected"
  echo "    Run: docker compose up -d db"
  exit 1
fi

# 2. Backend
echo ""
echo "[2/4] Backend..."
cd "$ROOT/backend"
if [ ! -d venv ]; then python3 -m venv venv; fi
source venv/bin/activate
pip install -q -r requirements.txt

pkill -f "uvicorn app.main:app" 2>/dev/null || true
sleep 1
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > /tmp/cyberguard-backend.log 2>&1 &

for i in 1 2 3 4 5 6; do
  sleep 2
  if curl -sf http://localhost:8000/api/health | grep -q ok; then
    break
  fi
done

if curl -sf http://localhost:8000/api/health | grep -q ok; then
  echo "  ✓ Backend running → http://localhost:8000"
else
  echo "  ✗ Backend failed. Check: tail /tmp/cyberguard-backend.log"
  exit 1
fi

# 3. Seed data if empty
STATS=$(curl -s http://localhost:8000/api/data/stats)
METRICS=$(echo "$STATS" | python3 -c "import sys,json; print(json.load(sys.stdin).get('metrics',0))" 2>/dev/null || echo 0)
if [ "$METRICS" -lt 100 ]; then
  echo ""
  echo "[3/4] Seeding demo data (first run)..."
  python "$ROOT/scripts/seed_data.py" 30
else
  echo ""
  echo "[3/4] Data already seeded ($METRICS metrics)"
fi

# 4. Frontend
echo ""
echo "[4/4] Frontend..."
cd "$ROOT/frontend"
npm install --silent 2>/dev/null
pkill -f "vite" 2>/dev/null || true
sleep 1
nohup npm run dev -- --host 0.0.0.0 > /tmp/cyberguard-frontend.log 2>&1 &
sleep 3

if curl -s -o /dev/null -w "%{http_code}" http://localhost:5173 | grep -q 200; then
  echo "  ✓ Frontend running → http://localhost:5173"
else
  echo "  ✗ Frontend failed. Check: tail /tmp/cyberguard-frontend.log"
fi

# Status
echo ""
echo "╔══════════════════════════════════════╗"
echo "║           SYSTEM CONNECTED           ║"
echo "╠══════════════════════════════════════╣"
curl -s http://localhost:8000/api/system/status | python3 -m json.tool 2>/dev/null || true
echo ""
echo "  Dashboard:  http://localhost:5173"
echo "  API Docs:   http://localhost:8000/docs"
echo "  Stop all:   pkill -f uvicorn; pkill -f vite"
echo "╚══════════════════════════════════════╝"
