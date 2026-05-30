# 🚀 Live Link Deploy Guide (100% Free — No Render)

Terminal run pannama **yaru vena online paakalam**.  
Stack: **GitHub** + **Neon DB (free)** + **Fly.io backend (free)** + **Vercel frontend (free)**

---

## Final URLs (example)

| Part | URL |
|------|-----|
| **Dashboard (share this)** | `https://cyberguard-ai.vercel.app` |
| **API** | `https://cyberguard-ai-api.fly.dev` |
| **API Docs** | `https://cyberguard-ai-api.fly.dev/docs` |

---

## Step 1 — GitHub-la upload

```bash
cd /home/dell/Documents/project

# Git init (first time only)
git init
git add .
git commit -m "CyberGuard AI - final year project"

# GitHub.com la new repo create pannunga (e.g. cyberguard-ai)
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/cyberguard-ai.git
git push -u origin main
```

**Important:** `.env`, `venv/`, `node_modules/` upload aagathu — `.gitignore` already set.

---

## Step 2 — Free PostgreSQL (Neon)

1. Open [https://neon.tech](https://neon.tech) → Sign up (free)
2. **New Project** → name: `cyberguard`
3. Copy connection string (looks like):
   ```
   postgresql://user:pass@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require
   ```
4. **Async format-ku change pannunga** (backend-ku):
   ```
   postgresql+asyncpg://user:pass@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?ssl=require
   ```
   - `postgresql://` → `postgresql+asyncpg://`
   - `sslmode=require` → `ssl=require`

---

## Step 3 — Backend deploy (Fly.io — FREE, Render illa)

1. Install Fly CLI:
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```
2. Sign up: [https://fly.io](https://fly.io) (free tier — card verify sometimes needed)
3. Deploy:
   ```bash
   cd backend
   fly auth login
   fly launch
   ```
   - App name: `cyberguard-ai-api` (or unique name)
   - Region: `sin` (Singapore) or nearest
   - PostgreSQL add pannatha — Neon use pannrom
   - Deploy now? **Yes**

4. Secrets set pannunga:
   ```bash
   fly secrets set DATABASE_URL="postgresql+asyncpg://USER:PASS@ep-xxx.neon.tech/neondb?ssl=require"
   fly secrets set CORS_ORIGINS="https://YOUR-APP.vercel.app,http://localhost:5173"
   fly secrets set AUTO_SEED_ON_STARTUP="true"
   fly secrets set OLLAMA_BASE_URL=""
   ```
   > Cloud-la Ollama illa — AI rule-engine fallback use aagum (OK for demo).

5. Deploy again:
   ```bash
   fly deploy
   ```

6. Test:
   ```bash
   curl https://cyberguard-ai-api.fly.dev/api/health
   ```
   Response: `{"status":"ok","service":"CyberGuard AI"}`

---

## Step 4 — Frontend deploy (Vercel — FREE)

1. Open [https://vercel.com](https://vercel.com) → Sign up with **GitHub**
2. **Add New Project** → Import your `cyberguard-ai` repo
3. Settings:
   - **Root Directory:** `frontend`
   - **Framework:** Vite
   - **Build Command:** `npm run build`
   - **Output:** `dist`

4. **Environment Variables** add pannunga:
   | Name | Value |
   |------|-------|
   | `VITE_API_URL` | `https://cyberguard-ai-api.fly.dev` |
   | `VITE_WS_URL` | `wss://cyberguard-ai-api.fly.dev` |

5. **Deploy** click pannunga

6. Vercel URL copy pannunga (e.g. `https://cyberguard-ai.vercel.app`)

7. **Fly.io CORS update** (Vercel URL set pannunga):
   ```bash
   cd backend
   fly secrets set CORS_ORIGINS="https://cyberguard-ai.vercel.app,http://localhost:5173"
   ```

---

## Step 5 — Live link share

Vercel URL-a viva / friends / recruiter-ku share pannalam:
```
https://YOUR-APP.vercel.app
```

First open slow aagalam (Fly.io free tier sleep mode) — 10–20 sec wait, apram fast.

---

## GitHub Pages (alternative — Vercel illana)

1. Repo → **Settings** → **Pages** → Source: **GitHub Actions**
2. Create `.github/workflows/deploy-pages.yml` (already in repo)
3. Repo **Settings** → **Secrets** → add:
   - `VITE_API_URL`
   - `VITE_WS_URL`
4. Push pannina auto deploy aagum: `https://YOUR_USERNAME.github.io/cyberguard-ai/`

---

## Local vs Cloud difference

| Feature | Local | Cloud (live link) |
|---------|-------|-------------------|
| Dashboard UI | ✅ | ✅ |
| Demo data (8000+ records) | ✅ | ✅ (auto-seed) |
| System metrics | Your PC | Fly.io server |
| USB / GPIO hardware | ✅ | ❌ (local only) |
| Ollama AI | ✅ | Rule-engine fallback |
| WebSocket live | ✅ | ✅ |

---

## Troubleshooting

**"Backend not connected"**
- Vercel env vars correct-a check pannunga
- Fly app running: `fly status`
- CORS URL match aaganum

**Database error**
- Neon connection string `+asyncpg` format
- `ssl=require` irukkanum

**WebSocket fail**
- `VITE_WS_URL` must be `wss://` (not `ws://`) for HTTPS sites

---

## Cost summary

| Service | Cost |
|---------|------|
| GitHub | Free |
| Neon PostgreSQL | Free (512 MB) |
| Fly.io backend | Free tier |
| Vercel frontend | Free |
| **Total** | **₹0 / $0** |

Render use pannala — 100% free stack.
