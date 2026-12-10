# Hostinger Deployment Compatibility Report — AI630 Robotics Simulation

**Target Domain:** `roboticssimulator.online`  
**Hosting Tier Evaluated:** Hostinger Unlimited Web Hosting (Shared/Cloud) vs. Hostinger KVM VPS  
**Reference Basis:** Project stack verified in `Documentation/PROJECT_TECHNICAL_ANALYSIS.md` and official Hostinger platform documentation (`hostinger.com`).

> [!IMPORTANT]
> **Subscription vs. Platform Capabilities Distinction:**  
> Exact entitlements of your specific Hostinger "Unlimited" subscription (e.g., whether your plan includes hPanel **Node.js Web Apps**, SSH access, exact MySQL server version, remote MySQL permissions, and PHP/CPU/RAM limits) are **UNVERIFIED** from this local workspace because hPanel account details were not inspected. All platform assessments below reflect **general Hostinger documentation** for Shared/Web Hosting versus KVM VPS plans.

---

## 1. Compatibility Matrix

| Component | Project Requirement | Hostinger Unlimited (Shared/Web) | Hostinger KVM VPS |
|---|---|---|---|
| **Frontend (`frontend/`)** | Static SPA (`frontend/dist/` from `npm run build`), `BrowserRouter` SPA fallback | **COMPATIBLE** — Upload `dist/` to `public_html` with `.htaccess` rewrite rules (or use hPanel Node.js Web Apps if included in plan) | **COMPATIBLE** — Serve via Nginx (`frontend/nginx.conf`) or Docker |
| **Backend (`backend/`)** | Python `>=3.10`, FastAPI, persistent `uvicorn` ASGI process, `numpy`, `alembic`, `pymysql` | **NOT COMPATIBLE** — Shared hosting lacks persistent ASGI daemon support (`uvicorn`) and custom Python/pip environments | **COMPATIBLE** — Full root access for Python `venv` + `uvicorn` (`systemd`) or Docker |
| **Worker (`app.workers.runner`)** | Optional persistent Python polling process (API falls back to `BackgroundTasks`) | **NOT COMPATIBLE** — No long-running background Python daemons | **COMPATIBLE** — Run via `systemd` or Docker Compose `worker` service |
| **Database (MySQL 8.0)** | MySQL 8.0 (`utf8mb4`), JSON columns, Alembic migrations | **PARTIAL / UNVERIFIED** — Shared MySQL is provided, but version (`8.0` vs MariaDB) and remote TCP access from an external backend are plan-dependent | **COMPATIBLE** — Full MySQL 8.0 (`mysql:8.0` container or native `mysqld`) |
| **Docker (`docker-compose.yml`)** | Multi-container Docker Engine + Compose (`mysql`, `backend`, `worker`, `frontend`) | **NOT SUPPORTED** — Shared hosting provides no root/container runtime | **COMPATIBLE** — Hostinger KVM VPS provides Docker OS templates & full Compose support |
| **GitHub Private Repo Deploy** | Private repo `invisioncoai-a11y/Robotics-Simulation` (`main`) | **COMPATIBLE (Static/Node)** — hPanel Git / Node.js Web Apps supports GitHub OAuth App scoped to private repos | **COMPATIBLE** — SSH deploy keys / GitHub Actions + `git pull` + `docker compose` |

---

## 2. Detailed Platform Assessment

### 2.1 Frontend Hosting & Node.js Support
- The React 18 + Vite frontend compiles (`tsc && vite build`) into pure static assets inside `frontend/dist/` (`index.html`, CSS, JS). Node.js is **only required at build time**, not at runtime.
- **On Hostinger Unlimited (Shared/Web):**
  - **Static Upload / CI Build:** Fully supported on `public_html`. Because `App.tsx` uses `BrowserRouter`, an `.htaccess` rewrite file in `public_html` is mandatory so refreshes on `/simulation`, `/mazes`, `/experiments/:id`, etc. route to `/index.html`.
  - **Hostinger Node.js Web Apps (hPanel):** Supported on eligible Business/Cloud/Web App plans; connects to private GitHub repos via OAuth and runs `npm install` + `npm run build` automatically. *(Availability on your exact "Unlimited" plan is UNVERIFIED.)*

### 2.2 Backend Hosting & Python Support
- The backend is a **Python FastAPI ASGI** application (`backend/app/main.py`) requiring:
  - Python `3.10+` (`3.11-slim` in Docker), `numpy`, `sqlalchemy`, `alembic`, `pymysql`, `cryptography`, and a persistent `uvicorn` ASGI server on port `8000`.
- **On Hostinger Unlimited (Shared/Web):**
  - According to Hostinger documentation, standard Shared Web Hosting is optimized for PHP/WordPress (and Node.js Web Apps on supported plans) and **does not support persistent Python ASGI servers (`uvicorn`) or full custom Python backend frameworks like FastAPI**.
  - Even if basic CGI/WSGI scripts exist on certain legacy shared tiers, FastAPI's ASGI lifecycle, `BackgroundTasks` thread execution, and NumPy dependency stack cannot run reliably there.
- **Conclusion:** **Additional hosting is required** for the FastAPI backend (either a **Hostinger KVM VPS** or an external Python/Docker PaaS such as Railway, Render, or Fly.io).

### 2.3 Docker Support
- Hostinger Shared/Unlimited hosting does **not** support Docker or `docker-compose.yml`.
- Hostinger **KVM VPS** plans support Docker natively (including 1-click Ubuntu + Docker templates).

### 2.4 GitHub Integration & Private Repository Deployment
- **hPanel Git Integration:** Uses the official **Hostinger GitHub App** (OAuth) where access can be scoped specifically to the private repository `invisioncoai-a11y/Robotics-Simulation` on branch `main`.
- **Caveat for Vite SPAs:** Standard hPanel `Advanced -> GIT` pulls repository source files directly to `public_html` without running `npm run build`. For `roboticssimulator.online` on Shared Hosting, you must either:
  1. Use hPanel **Node.js Web Apps** (if available on your plan) to run `npm run build` and serve `dist/`, **or**
  2. Use **GitHub Actions** to run `npm run build` with production `VITE_API_BASE_URL` and upload `frontend/dist/` (plus `.htaccess`) via FTP/SFTP/SSH, **or**
  3. Deploy via **Docker Compose** on a Hostinger KVM VPS where `frontend/Dockerfile` builds `dist/` inside `node:20-alpine` and serves it via `nginx:alpine`.

---

## 3. Production Build, Startup, Env Vars & Resource Requirements

### Build & Startup Commands
- **Frontend Production Build:**
  ```bash
  cd frontend
  npm ci
  VITE_API_BASE_URL=https://api.roboticssimulator.online/api/v1 npm run build
  # Output: frontend/dist/
  ```
  *(If served behind a single-origin reverse proxy such as Nginx on a VPS routing `/api/` to `:8000`, set `VITE_API_BASE_URL=/api/v1`.)*
- **Backend Database Migration & Startup:**
  ```bash
  cd backend
  python -m alembic upgrade head
  python -m app.persistence.seed
  uvicorn app.main:app --host 0.0.0.0 --port 8000
  ```
- **Optional Worker Process:**
  ```bash
  cd backend
  python -m app.workers.runner
  ```

### Required Production Environment Variables
- **Frontend (build-time):**
  - `VITE_API_BASE_URL` — e.g. `https://api.roboticssimulator.online/api/v1` (or `/api/v1` for same-origin proxy)
- **Backend (runtime):**
  - `DATABASE_URL` — e.g. `mysql+pymysql://<db_user>:<db_password>@<db_host>:3306/robotics_lab`
  - `ENVIRONMENT=production`
  - `CORS_ORIGINS=["https://roboticssimulator.online","https://www.roboticssimulator.online"]`
  - `HOST=0.0.0.0`, `PORT=8000`
  - `WORKER_CONCURRENCY=2`, `WORKER_POLL_INTERVAL=1.0` (if running `worker`)

### Estimated Server Resources
- **Frontend only (Static/Nginx):** Minimal (< 100 MB RAM, < 50 MB disk for `dist/`).
- **Backend + Worker + MySQL 8.0 (VPS/Container):** Minimum **2 vCPU / 2 GB RAM** (recommended **2 vCPU / 4 GB RAM** + 20 GB SSD) to accommodate MySQL 8.0 (~400–700 MB RAM), Python/FastAPI/NumPy workers, and multi-seed RL experiment execution without OOM kills.

---

## 4. Recommended Deployment Method for Next Phase

Because Hostinger Unlimited (Shared/Web) can host the React SPA frontend (`roboticssimulator.online`) **but cannot host the FastAPI Python backend or Docker stack**, two clean deployment architectures are recommended (do not deploy yet):

1. **Recommended Option A — Hybrid (Keep Hostinger Unlimited + Add Backend VPS/PaaS):**
   - Host `frontend/dist/` on **Hostinger Unlimited** at `https://roboticssimulator.online` (with `.htaccess` SPA fallback + SSL).
   - Host `backend/` + `mysql` (`mysql:8.0`) on a **Hostinger KVM VPS** (or Railway/Render/Fly.io) mapped to `https://api.roboticssimulator.online`.
   - Build frontend with `VITE_API_BASE_URL=https://api.roboticssimulator.online/api/v1` and set backend `CORS_ORIGINS=["https://roboticssimulator.online","https://www.roboticssimulator.online"]`.

2. **Recommended Option B — Single-Host Docker Compose on Hostinger KVM VPS:**
   - Provision a **Hostinger KVM VPS** (Ubuntu + Docker), clone the private repo via SSH deploy key, configure `.env` with production DB credentials and domain CORS, and run `docker compose up -d --build` behind a host Nginx + Let's Encrypt SSL reverse proxy for `https://roboticssimulator.online` (routing `/` to frontend and `/api/` to backend `:8000`).
