# AI630 — Intelligent Autonomous Robot Navigation Platform

**Course:** AI630 – Robotics and Planning (Yarmouk University, First Semester 2026/2027)  
**Author:** Yaser Khalifah Alomari (Student ID: 2024751005)

An end-to-end full-stack robotics simulation and reinforcement learning benchmarking platform for autonomous mobile robot navigation in stochastic discrete 2D grid-world environments.

---

## Architecture & Technology Stack

- **Frontend (`frontend/`):** React 18, TypeScript, Vite 5, Tailwind CSS, Zustand, TanStack React Query, Recharts, Lucide React
- **Backend (`backend/`):** Python 3.10+, FastAPI, Uvicorn, Pydantic v2 / Pydantic Settings, SQLAlchemy 2.x, Alembic, PyMySQL, NumPy
- **Database:** MySQL 8.0 (`robotics_lab` schema managed via Alembic)
- **Containerization:** Docker Compose (`mysql`, `backend`, `worker`, `frontend` served by Nginx)

---

## Implemented Robotics & AI Algorithms

All Markov Decision Process (MDP), Dynamic Programming, Reinforcement Learning, and maze validation computations execute server-side in Python (`backend/app/core/` and `backend/app/algorithms/`):

| Algorithm / Module | Type | Source |
|---|---|---|
| **GridWorldEnv** | Stochastic 2D Grid-World MDP (`0.8` intended, `0.1` slip left/right) | `backend/app/core/environment.py` |
| **MarkovDecisionProcess** | Formal `<S, A, P, R, gamma>` transition model | `backend/app/core/mdp.py` |
| **Value Iteration** | Model-Based Dynamic Programming | `backend/app/algorithms/value_iteration.py` |
| **Policy Iteration** | Model-Based Dynamic Programming | `backend/app/algorithms/policy_iteration.py` |
| **Q-Learning** | Model-Free Off-Policy Temporal Difference Control | `backend/app/algorithms/q_learning.py` |
| **SARSA** | Model-Free On-Policy Temporal Difference Control | `backend/app/algorithms/sarsa.py` |
| **Dyna-Q** | Integrated Planning & Learning (`k` simulated sweeps) | `backend/app/algorithms/dyna_q.py` |
| **Monte Carlo Control** | First-Visit Episodic Return Averaging | `backend/app/algorithms/monte_carlo.py` |
| **MazeValidator (BFS)** | Breadth-First Search reachability & shortest-path check | `backend/app/core/maze_validator.py` |

---

## Project Structure

```text
.
├── backend/                  # FastAPI REST API, MDP & RL algorithms, Alembic migrations
├── frontend/                 # React + TypeScript + Vite SPA & Nginx production config
├── experimental_results/     # Empirical benchmark CSVs, JSONs, and matplotlib plots
├── presentation/             # AI630_Final_Presentation.pptx
├── report/                   # AI630_Final_Technical_Report.pdf
├── scripts/                  # Development startup (run_dev.ps1) & benchmark runner
├── Documentation/            # Technical analysis, validation, Hostinger & final reports
├── docker-compose.yml        # Multi-service orchestration (mysql, backend, worker, frontend)
└── .env.example              # Environment variable template
```

---

## Local Development Setup

### Prerequisites
- Python 3.10+
- Node.js 18+ / 20+ with npm
- MySQL 8.0+ (or Docker Desktop)

### Option 1: Native Local Setup (Windows PowerShell)

1. **Create MySQL Database:**
   ```sql
   CREATE DATABASE IF NOT EXISTS robotics_lab CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

2. **Configure Environment Files:**
   - Copy `backend/.env.example` to `backend/.env` and update `DATABASE_URL` if needed.
   - Copy `frontend/.env.example` to `frontend/.env` (`VITE_API_BASE_URL=http://localhost:8000/api/v1`).

3. **Backend Setup & Start:**
   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python -m alembic upgrade head
   python -m app.persistence.seed
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```

4. **Frontend Setup & Start (new terminal):**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

5. **Access:**
   - Frontend: `http://localhost:5173`
   - Backend API Docs (Swagger): `http://localhost:8000/docs`

*(You can also use `.\scripts\run_dev.ps1` once dependencies and `.env` files are configured.)*

### Option 2: Docker Compose

```powershell
docker compose up --build
```

- Frontend (Nginx): `http://localhost:5173`
- Backend API: `http://localhost:8000/docs`
- MySQL 8.0 host port: `3307`

---

## Core API Endpoints (`/api/v1`)

- `GET /api/v1/health` — Service & MySQL connectivity check
- `GET /api/v1/algorithms` — List available algorithms and default hyperparameters
- `GET|POST /api/v1/mazes`, `GET|PUT|DELETE /api/v1/mazes/{id}` — Maze CRUD
- `POST /api/v1/mazes/validate`, `POST /api/v1/mazes/generate` — BFS validation & preset generation
- `GET|POST /api/v1/experiments`, `GET /api/v1/experiments/{id}` — Multi-seed experiment management
- `POST /api/v1/experiments/{id}/cancel` — Cancel active experiment
- `GET /api/v1/experiments/{id}/results`, `GET /api/v1/experiments/{id}/traces` — Metrics, curves & trajectories
- `GET /api/v1/experiments/{id}/export?format=json|csv` — Export experiment metrics

---

## Automated Testing & Experiment Reproducibility

### Backend Tests (Pytest)
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```

### Frontend Tests (Vitest + React Testing Library)
```powershell
cd frontend
npm run test
```

### End-to-End Tests (Playwright)
With the backend (`127.0.0.1:8000`) and frontend (`127.0.0.1:5173`) running:
```powershell
python frontend/tests_e2e/test_e2e_robotics.py
```

### Reproducing Official Experiments & Figures
```powershell
# Fast isolated smoke test
.\backend\venv\Scripts\python.exe scripts/execute_official_experiments.py --smoke-test

# Full official multi-seed experiments (outputs CSV, JSON, PNG into experimental_results/)
.\backend\venv\Scripts\python.exe scripts/execute_official_experiments.py
```

---

## Production Deployment (Hetzner VPS + Namecheap HTTPS)

Production container orchestration and automatic Let's Encrypt TLS reverse proxying via Caddy are pre-configured without altering local development (`docker-compose.yml`):

- `docker-compose.prod.yml` — Internal-only `mysql`, `backend`, `worker`, `frontend` plus public Caddy HTTPS proxy (`80`/`443`)
- `deploy/Caddyfile` — Automatic TLS + reverse proxy (`/api/*` -> `backend:8000`, `/*` -> `frontend:80`)
- `.env.prod.example` — Production environment template (MySQL credentials, `API_ACCESS_TOKEN`, `ENABLE_DOCS=false`, rate & concurrency limits)
- [Documentation/HETZNER_DEPLOYMENT_GUIDE.md](Documentation/HETZNER_DEPLOYMENT_GUIDE.md) — Step-by-step VPS provisioning, firewall, DNS `A` record, backup/restore, and secret rotation guide

---

## Documentation

- [Documentation/PROJECT_TECHNICAL_ANALYSIS.md](Documentation/PROJECT_TECHNICAL_ANALYSIS.md)
- [Documentation/LOCAL_VALIDATION_REPORT.md](Documentation/LOCAL_VALIDATION_REPORT.md)
- [Documentation/HOSTINGER_COMPATIBILITY_REPORT.md](Documentation/HOSTINGER_COMPATIBILITY_REPORT.md)
- [Documentation/HETZNER_DEPLOYMENT_GUIDE.md](Documentation/HETZNER_DEPLOYMENT_GUIDE.md)
- [Documentation/FINAL_REPORT.md](Documentation/FINAL_REPORT.md)
