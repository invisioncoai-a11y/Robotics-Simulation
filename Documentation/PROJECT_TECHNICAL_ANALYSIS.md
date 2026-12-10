# Project Technical Analysis — AI630 Robotics Simulation

**Project Title:** Intelligent Autonomous Robot Navigation Using Planning and Reinforcement Learning  
**Course:** AI630 – Robotics and Planning (Yarmouk University, First Semester 2026/2027)  
**Target Production Domain:** `roboticssimulator.online`  
**Analysis Basis:** Direct inspection of source files, dependency manifests, lock files, Docker configurations, and environment templates in the workspace.

---

## 1. High-Level System Architecture

The application is a decoupled full-stack client–server platform consisting of a React/TypeScript Single-Page Application (SPA) frontend, a Python/FastAPI REST API backend, an optional background polling worker process, and a MySQL 8.0 relational database. All robotics, MDP, Dynamic Programming, and Reinforcement Learning computations execute server-side in Python; the frontend handles maze editing, experiment configuration, status polling, and interactive trajectory/value-heatmap/chart visualization.

```mermaid
flowchart LR
    User["User Browser"] -->|"HTTP / SPA"| FE["Frontend (React 18 + Vite / Nginx)<br/>Dev: :5173 | Docker: :5173 -> :80"]
    FE -->|"REST JSON (/api/v1/*)"| API["Backend API (FastAPI + Uvicorn)<br/>Port :8000"]
    API -->|"BackgroundTasks (fallback)"| Engine["Simulation Engine<br/>(GridWorldEnv, MDP, DP, RL)"]
    API <-->|"SQLAlchemy 2.x + PyMySQL"| DB[("MySQL 8.0<br/>robotics_lab (:3306 / Docker :3307)")]
    Worker["Optional Worker Process<br/>(python -m app.workers.runner)"] <-->|"Poll queued experiments"| DB
    Worker --> Engine
```

---

## 2. Frontend Technical Specification

Verified against [frontend/package.json](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/package.json), [frontend/package-lock.json](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/package-lock.json), [frontend/vite.config.ts](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/vite.config.ts), [frontend/tsconfig.json](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/tsconfig.json), [frontend/nginx.conf](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/nginx.conf), and [frontend/src/services/api.ts](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/src/services/api.ts).

| Attribute | Verified Value |
|---|---|
| **Programming Languages** | TypeScript (`5.9.3` installed; `^5.4.3` declared), TSX, CSS, HTML5 |
| **Framework & Version** | React `18.3.1` (`^18.2.0` declared), `react-dom` `18.3.1` |
| **Routing** | `react-router-dom` `6.30.6` (`BrowserRouter` client-side routing) |
| **Server State / Caching** | `@tanstack/react-query` `5.105.0` |
| **Client State Stores** | `zustand` `4.5.7` (`mazeEditorStore`, `simulationPlaybackStore`, `uiPreferencesStore`) |
| **Data Visualization & Icons** | `recharts` `2.15.4`, `lucide-react` `0.363.0` |
| **Styling & Utilities** | `tailwindcss` `3.4.19`, `postcss` `^8.4.38`, `autoprefixer` `^10.4.19`, `clsx` `2.1.1`, `tailwind-merge` `2.6.1` |
| **Build Tools** | `vite` `5.4.21` (`@vitejs/plugin-react` `^4.2.1`), `tsc` (TypeScript compiler) |
| **Package Manager** | `npm` (`package-lock.json` present; local Node `v24.14.0` / npm `11.18.0`; Docker `node:20-alpine`) |
| **Development Command** | `npm run dev` (`vite` on `127.0.0.1:5173` with `/api` proxy to `http://127.0.0.1:8000`) |
| **Production Build Command** | `npm run build` (`tsc && vite build`) |
| **Preview Command** | `npm run preview` (`vite preview`) |
| **Test Script** | `npm run test` (`vitest run`) — *Note: `vitest` is not listed in `devDependencies`* |
| **Production Output Directory** | `frontend/dist` |
| **API Communication** | Native `fetch` wrapper in `api.ts` using `import.meta.env.VITE_API_BASE_URL || "/api/v1"` |
| **Environment Variables** | `VITE_API_BASE_URL` (compile-time Vite variable; `.env` currently sets `http://localhost:8000/api/v1`) |
| **Network Ports** | `5173` (Vite dev server & Docker host port); `80` (Nginx container internal port) |
| **Static Hosting Compatibility** | **Fully compatible** — builds to static HTML/JS/CSS in `frontend/dist/`. Requires SPA fallback (`try_files $uri $uri/ /index.html` or Apache `.htaccess` rewrite) for `BrowserRouter` routes and an accessible backend API URL via `VITE_API_BASE_URL` or reverse proxy `/api/`. |

### Frontend Pages & Routes
Defined in [frontend/src/App.tsx](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/src/App.tsx):
- `/` — `DashboardPage`
- `/mazes` — `MazesLibraryPage`
- `/mazes/new` and `/mazes/:id/edit` — `MazeBuilderPage`
- `/simulation` — `SimulationLabPage`
- `/experiments` — `ExperimentsHistoryPage` (includes one-click presets for Experiments A, B, C, D)
- `/experiments/:id` and `/compare/:id` — `ComparisonPage`
- `/learn` — `LearnPage`
- `*` — `NotFoundPage`

---

## 3. Backend Technical Specification

Verified against [backend/requirements.txt](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/requirements.txt), [backend/pyproject.toml](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/pyproject.toml), [backend/app/main.py](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/app/main.py), [backend/app/configuration.py](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/app/configuration.py), and [backend/app/persistence/models.py](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/app/persistence/models.py).

| Attribute | Verified Value |
|---|---|
| **Programming Language** | Python (`>=3.10` required; `3.12.10` in local `venv`; `python:3.11-slim` in Docker) |
| **Framework & Version** | FastAPI `0.162.2` (`>=0.110.0` declared), Starlette `1.10.0` |
| **ASGI Server** | Uvicorn `0.54.0` (`uvicorn[standard]>=0.28.0`) |
| **ORM & Migrations** | SQLAlchemy `2.1.8` (`>=2.0.28`), Alembic `1.20.1` (`>=1.13.1`) |
| **Database Driver** | PyMySQL `1.2.3` (`>=1.1.0`) + `cryptography` `50.0.2` (`>=42.0.0`) |
| **Validation & Settings** | Pydantic `2.14.3` (`>=2.6.0`), `pydantic-settings` `2.16.2` (`>=2.2.0`) |
| **Scientific Computing** | NumPy `2.5.4` (`>=1.26.0`) |
| **Testing / HTTP / Forms** | `pytest` `9.2.0`, `httpx` `0.28.1`, `python-multipart` `0.0.33` |
| **Database Requirements** | **MySQL 8.0** (`mysql+pymysql://...`). Schema defines 5 tables: `mazes`, `experiments`, `algorithm_runs`, `training_history`, `evaluation_results` (migration `73a615f2fc33`). Startup `lifespan` also runs `Base.metadata.create_all` and seeds 3 default mazes. |
| **Authentication** | **None implemented** (all endpoints are unauthenticated; `SECRET_KEY` appears only in root `.env.example` and is unused by `Settings`). |
| **CORS Configuration** | FastAPI `CORSMiddleware` reading JSON array from `CORS_ORIGINS` (`allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`). Default: `["http://localhost:5173","http://localhost:3000","http://127.0.0.1:5173"]`. |
| **Environment Variables** | `DATABASE_URL`, `TEST_DATABASE_URL`, `HOST`, `PORT`, `ENVIRONMENT`, `CORS_ORIGINS`, `WORKER_CONCURRENCY`, `WORKER_POLL_INTERVAL` |
| **Network Ports** | `8000` (local default `127.0.0.1:8000`; Docker `0.0.0.0:8000`) |
| **Production Startup Command** | API: `uvicorn app.main:app --host 0.0.0.0 --port 8000` (preceded by `alembic upgrade head`). Optional worker: `python -m app.workers.runner`. |
| **Server & Process Requirements** | Requires a **persistent Python ASGI process** (`uvicorn`) plus a **MySQL 8.0 server** (and optionally the persistent `app.workers.runner` polling process, though FastAPI `BackgroundTasks` acts as an automatic in-process fallback). |

### Backend REST API Endpoints
Mounted in [backend/app/main.py](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/app/main.py):
- `GET /` — Service metadata & docs links
- `GET /docs`, `GET /redoc` — Interactive OpenAPI documentation
- `GET /api/v1/health` — Database connectivity & environment status
- `GET /api/v1/algorithms` — Metadata & default parameters for all 6 implemented algorithms
- `GET /api/v1/mazes`, `POST /api/v1/mazes`, `GET /api/v1/mazes/{maze_id}`, `PUT /api/v1/mazes/{maze_id}`, `DELETE /api/v1/mazes/{maze_id}` — Maze CRUD
- `POST /api/v1/mazes/validate` — Grid, coordinate, and BFS reachability validation
- `POST /api/v1/mazes/generate` — Procedural maze generation (`empty`, `simple`, `complex`, `corridor`, `obstacle_dense`, `random`)
- `GET /api/v1/experiments`, `POST /api/v1/experiments`, `GET /api/v1/experiments/{experiment_id}` — Experiment lifecycle & multi-seed execution
- `POST /api/v1/experiments/{experiment_id}/cancel` — Cancel queued/running experiment
- `GET /api/v1/experiments/{experiment_id}/results` — Aggregated metrics, insights, learning curves, convergence history
- `GET /api/v1/experiments/{experiment_id}/traces` — Sample trajectories, policies, value tables, Q-tables
- `GET /api/v1/experiments/{experiment_id}/export?format=json|csv` — JSON or CSV result download

---

## 4. Docker & Containerization Analysis

Verified against [docker-compose.yml](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/docker-compose.yml), [backend/Dockerfile](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/Dockerfile), [backend/docker-entrypoint.sh](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/docker-entrypoint.sh), and [frontend/Dockerfile](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/frontend/Dockerfile).

| Service | Image / Build Context | Container Name | Port Mapping | Dependencies & Volumes |
|---|---|---|---|---|
| `mysql` | `mysql:8.0` | `robotics_mysql` | `3307:3306` | Volume `mysql_data:/var/lib/mysql`; healthcheck via `mysqladmin ping` |
| `backend` | `./backend/Dockerfile` (`python:3.11-slim`) | `robotics_backend` | `8000:8000` | `depends_on: mysql (service_healthy)`; runs `alembic upgrade head` then `uvicorn` |
| `worker` | `./backend/Dockerfile` (`python:3.11-slim`) | `robotics_worker` | None | `depends_on: mysql (service_healthy)`; runs `python -m app.workers.runner` |
| `frontend` | `./frontend/Dockerfile` (`node:20-alpine` -> `nginx:alpine`) | `robotics_frontend` | `5173:80` | `depends_on: backend`; Nginx serves `/usr/share/nginx/html` and proxies `/api/` to `http://backend:8000/api/` |

- **Network Configuration:** Uses Docker Compose's default bridge network where `frontend` resolves `backend:8000` and `backend`/`worker` resolve `mysql:3306`.
- **Is Docker Mandatory?** **No (Optional).** Both `RUN_INSTRUCTIONS.txt` and `scripts/run_dev.ps1` support native execution using Python `venv` + Uvicorn, Node/npm + Vite, and local MySQL 8.0.

---

## 5. Robotics & AI Algorithms Inventory

Verified directly from [backend/app/core/](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/app/core/environment.py) and [backend/app/algorithms/](file:///a:/first%20semester%202027/robotics/project/AI630_Yaser_Khalifah_Alomari_2024751005_Final_Submission/backend/app/algorithms/registry.py).

| Algorithm / Component | Implemented? | Source File | Execution Location & Role |
|---|---|---|---|
| **Grid-world Simulation** | **Yes** | `backend/app/core/environment.py` (`GridWorldEnv`) | Backend — 2D grid (`3x3`–`50x50`), 4 actions (`UP`, `RIGHT`, `DOWN`, `LEFT`), stochastic slip (`0.8/0.1/0.1`), collision & step/goal rewards |
| **Markov Decision Processes** | **Yes** | `backend/app/core/mdp.py` (`MarkovDecisionProcess`) | Backend — formal `<S, A, P, R, gamma>` transition model builder |
| **Value Iteration** | **Yes** | `backend/app/algorithms/value_iteration.py` (`ValueIteration`) | Backend — model-based DP Bellman optimality solver |
| **Policy Iteration** | **Yes** | `backend/app/algorithms/policy_iteration.py` (`PolicyIteration`) | Backend — model-based DP policy evaluation + improvement |
| **Q-Learning** | **Yes** | `backend/app/algorithms/q_learning.py` (`QLearning`) | Backend — model-free off-policy TD control |
| **SARSA** | **Yes** | `backend/app/algorithms/sarsa.py` (`SARSA`) | Backend — model-free on-policy TD control |
| **Temporal Difference Learning** | **Yes** | `q_learning.py`, `sarsa.py`, `dyna_q.py` | Backend — 1-step TD bootstrapping updates (`Q(s,a) += alpha * TD_error`) |
| **Dyna-Q** | **Yes** | `backend/app/algorithms/dyna_q.py` (`DynaQ`) | Backend — integrated direct RL + learned model + `k` simulated planning steps |
| **Monte Carlo** | **Yes** | `backend/app/algorithms/monte_carlo.py` (`MonteCarloControl`) | Backend — first-visit Monte Carlo episodic return averaging |
| **Path Planning (BFS)** | **Yes** | `backend/app/core/maze_validator.py` (`MazeValidator`) | Backend — Breadth-First Search shortest-path & reachability check for maze validation |
| **A\* Search** | **No** | — | Not implemented anywhere in the codebase |
| **Classical Planning (STRIPS/PDDL)** | **No** | — | Not implemented anywhere in the codebase |

### Frontend–Backend Algorithm Communication Flow
1. Frontend posts experiment configuration (`maze_id` or `maze_definition`, `algorithms` list with hyperparameters, `random_seeds`, `evaluation_episodes`) to `POST /api/v1/experiments`.
2. Backend (`ExperimentService.create_experiment`) persists the experiment and run records (`status="queued"`) in MySQL and enqueues `ExperimentService.execute_experiment` via FastAPI `BackgroundTasks` (or the standalone `worker` claims it from MySQL).
3. `ExperimentService.execute_experiment` runs multi-seed training/planning and greedy policy evaluation in Python, persisting `policy`, `value_table`, `q_table`, `training_history`, `evaluation_result`, and `sample_trajectory` back to MySQL.
4. Frontend polls `GET /api/v1/experiments/{id}` until `status === "completed"`, then fetches `GET /api/v1/experiments/{id}/results` and `GET /api/v1/experiments/{id}/traces` to render grid animations, policy arrows, $V(s)$ heatmaps, and Recharts learning curves.

---

## 6. Auxiliary Project Assets
- `experimental_results/` — Pre-generated CSVs, JSON exports, and PNG plots for Experiments A, B, C, D, and Alpha/Gamma sensitivity sweeps.
- `report/AI630_Final_Technical_Report.pdf` — Academic technical report (1.72 MB).
- `presentation/AI630_Final_Presentation.pptx` — Academic presentation deck (1.25 MB).
- `scripts/run_dev.ps1` — Windows PowerShell helper to run Alembic migrations, seed default mazes, and launch Uvicorn + Vite.
- `scripts/execute_official_experiments.py` — Offline script to execute official experiments via `ExperimentService` directly against MySQL.
