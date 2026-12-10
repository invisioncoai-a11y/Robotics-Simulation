# Local Validation Report — AI630 Robotics Simulation

**Validation Date:** 2026-12-10  
**Environment:** Windows 11, PowerShell 5.1, Python `3.12.10` (`backend/venv`), Node.js `v24.14.0`, npm `11.18.0`, MySQL `MySQL80` (running locally on `:3306`), Docker CLI `29.2.1` / Compose `v5.0.2`.

---

## 1. Validation Summary

| Check | Status | Details / Observed Result |
|---|---|---|
| **Backend Dependencies (`backend/venv`)** | **PASSED** | All required packages installed (`fastapi 0.162.2`, `uvicorn 0.54.0`, `sqlalchemy 2.1.8`, `alembic 1.20.1`, `pymysql 1.2.3`, `numpy 2.5.4`, `pydantic 2.14.3`, `pytest 9.2.0`, `httpx 0.28.1`). |
| **Frontend Dependencies (`frontend/node_modules`)** | **PASSED** | Dependencies installed (`react 18.3.1`, `vite 5.4.21`, `typescript 5.9.3`, `recharts 2.15.4`, `zustand 4.5.7`, `@tanstack/react-query 5.105.0`). |
| **Database & Alembic Migration** | **PASSED** | `check_database_connection()` returned `True`; `python -m alembic current` returned `73a615f2fc33 (head)`. |
| **Frontend TypeCheck & Production Build** | **PASSED** | `npm run build` (`tsc && vite build`) succeeded in `18.41s`; produced `frontend/dist/index.html` (`1.20 kB`), CSS (`32.13 kB`), JS (`718.66 kB`). Emitted Vite chunk-size warning (`> 500 kB`). |
| **Frontend Automated Tests (`npm run test`)** | **FAILED** | `vitest run` failed: `'vitest' is not recognized as an internal or external command` (`vitest` is absent from `frontend/package.json` `devDependencies`). |
| **Backend Automated Tests (`pytest`)** | **NO TESTS COLLECTED** | `pytest -v` collected `0 items` (no `backend/tests/` directory exists; exited with non-zero code `5`/`1` due to empty test suite). |
| **Backend Live API Verification** | **PASSED** | Uvicorn on `127.0.0.1:8000` served `/`, `/api/v1/health`, `/api/v1/algorithms` (6 algorithms), `/api/v1/mazes` (9 rows), `/api/v1/mazes/validate`, `/api/v1/mazes/generate`, Maze `POST`+`DELETE` CRUD, `/api/v1/experiments` (30 existing records), `/results`, `/traces`, and `/export?format=csv` (`200 OK`). |
| **Frontend–Backend Communication** | **PASSED** | Vite dev server (`127.0.0.1:5173`) proxied `/api/v1/health` to FastAPI (`127.0.0.1:8000`) returning `{"status":"healthy","database":"connected",...}`. `vite preview` served `frontend/dist` (`200 OK`) including SPA route fallback `/simulation` (`200 OK`). |
| **CORS Verification** | **PASSED (Dev) / BLOCKED (Prod Domain)** | `Origin: http://localhost:5173` returned `Access-Control-Allow-Origin: http://localhost:5173`. `Origin: https://roboticssimulator.online` returned empty header (not yet allowed in `CORS_ORIGINS`). |
| **Robotics Simulation Algorithms** | **PASSED** | Direct Python verification of `MazeValidator` (BFS) + all 6 algorithms (`value_iteration`, `policy_iteration`, `q_learning`, `sarsa`, `dyna_q`, `monte_carlo`) achieved `100.0%` evaluation success rate over 30 episodes on the 8×8 benchmark grid. |
| **Docker Compose Config Validation** | **PASSED (with warning)** | `docker compose config --quiet` exited `0` (warns that top-level `version: "3.8"` attribute is obsolete). |
| **Docker Services Live Runtime** | **NOT RUN (Blocked)** | `docker info` failed: Docker Desktop Linux engine pipe not running (`//./pipe/dockerDesktopLinuxEngine` not found). |

---

## 2. Detailed Verification Outputs

### 2.1 Frontend Build & Test Output
- `npm run build` (`tsc && vite build`):
  - `✓ 2364 modules transformed.`
  - `dist/index.html 1.20 kB | gzip: 0.68 kB`
  - `dist/assets/index--VGhegGc.css 32.13 kB | gzip: 6.25 kB`
  - `dist/assets/index-BZO7i3Gs.js 718.66 kB | gzip: 199.12 kB`
- `npm run test` (`vitest run`):
  - Failed because `vitest` is not declared in `frontend/package.json` and no frontend unit test files exist.

### 2.2 Backend Pytest & Robotics Algorithm Verification
- `pytest -v` in `backend/`:
  - `collecting ... collected 0 items` (`PytestConfigWarning: No files were found in testpaths` — `pyproject.toml` configures `testpaths = ["tests"]`, which does not exist).
- Direct verification of `GridWorldEnv` + `MazeValidator` + `create_algorithm` (`8x8` benchmark, `8` obstacles, `seed=42`, `30` evaluation episodes):
  - `MazeValidator` (BFS): `is_valid=True`, `is_reachable=True`, `shortest_path_length=14`
  - `value_iteration`: `100.0%` success, `17.53` avg steps, `+74.47` avg reward, `0.0069s`
  - `policy_iteration`: `100.0%` success, `16.7` avg steps, `+72.6` avg reward, `0.0616s`
  - `q_learning` (`300` episodes): `100.0%` success, `19.03` avg steps, `+70.87` avg reward, `0.4504s`
  - `sarsa` (`300` episodes): `100.0%` success, `18.17` avg steps, `+71.73` avg reward, `0.5002s`
  - `dyna_q` (`200` episodes, `k=5`): `100.0%` success, `18.7` avg steps, `+72.4` avg reward, `1.317s`
  - `monte_carlo` (`300` episodes): `100.0%` success, `34.17` avg steps, `-55.27` avg reward, `0.6592s`

---

## 3. Hardcoded Localhost & Environment Inventory

The following occurrences of `localhost` / `127.0.0.1` were identified:

| File | Line(s) | Value / Context | Production Impact |
|---|---|---|---|
| `frontend/.env` | 2 | `VITE_API_BASE_URL=http://localhost:8000/api/v1` | **CRITICAL:** Baked into `frontend/dist/assets/*.js` at build time (`BAKED_LOCALHOST_IN_DIST=True`). Production browsers on `roboticssimulator.online` would call the visitor's own `localhost:8000`. |
| `frontend/.env.example` | 2 | `VITE_API_BASE_URL=http://localhost:8000/api/v1` | Template default (safe if overridden at build time). |
| `frontend/vite.config.ts` | 14, 17 | `host: "127.0.0.1"`, proxy target `http://127.0.0.1:8000` | Dev-server only; no production impact. |
| `frontend/nginx.conf` | 3 | `server_name localhost;` | Container Nginx config; update/proxy for production domain if used directly. |
| `backend/.env` | 2–4, 7 | Local DB URI, `HOST=127.0.0.1`, `CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]` | Local environment file (must be excluded from Git and replaced in production). |
| `backend/app/configuration.py` | 9, 13, 16, 20, 31 | Fallback defaults for `database_url`, `host="127.0.0.1"`, `cors_origins` | Overridable via environment variables in production. |
| `docker-compose.yml` | 16, 32 | `mysqladmin ping -h localhost`, `CORS_ORIGINS` with `localhost:5173` / `localhost:3000` | `localhost` healthcheck is container-local (valid); `CORS_ORIGINS` needs production domain. |
| `backend/alembic.ini` | 89 | `sqlalchemy.url = driver://user:pass@localhost/dbname` | Overridden by `backend/alembic/env.py` via `settings.database_url`. |
| `scripts/run_dev.ps1` | 21–22, 25 | Local dev URLs and `--host 127.0.0.1 --port 8000` | Local dev script only. |

---

## 4. Identified Production Deployment Issues & Blockers

1. **Baked-in `localhost:8000` in Frontend Production Bundle:** Because `frontend/.env` defines `VITE_API_BASE_URL=http://localhost:8000/api/v1`, running `npm run build` embeds `http://localhost:8000/api/v1` into the compiled JavaScript. For `roboticssimulator.online`, the frontend must be built with `VITE_API_BASE_URL=https://<api-domain>/api/v1` (or `/api/v1` if reverse-proxied under the same origin).
2. **CORS Origins Restricted to Localhost:** `backend/app/configuration.py` and `backend/.env` only allow `localhost:5173` and `127.0.0.1:5173`. `CORS_ORIGINS` must include `["https://roboticssimulator.online","https://www.roboticssimulator.online"]` in production.
3. **SPA Client-Side Routing Fallback Required:** `App.tsx` uses `BrowserRouter`. Static hosting (Apache/LiteSpeed on Hostinger) requires rewrite rules (`.htaccess` or Nginx `try_files $uri $uri/ /index.html`) so direct visits or refreshes on `/simulation`, `/mazes`, `/experiments/:id`, etc. do not return HTTP 404.
4. **No Authentication / Rate Limiting:** All `/api/v1/mazes` (create/update/delete) and `/api/v1/experiments` (create/cancel) endpoints are open without authentication. Any public visitor on `roboticssimulator.online` could trigger compute-heavy RL runs or modify stored mazes unless access control or rate limiting is added at the reverse proxy or API layer.
5. **No Automated Test Suites Present:** Neither `backend/tests/` nor frontend Vitest specs exist (`pytest` collects 0 tests; `vitest` is missing from `package.json`).
6. **Docker Daemon Not Running Locally:** `docker compose up --build` could not be executed in this validation pass because Docker Desktop's Linux engine was stopped.
7. **Note in `scripts/execute_official_experiments.py`:** Line 15 writes plots/data to `../docs/experiments_data/plots` (which does not exist under `experimental_results/`), though it is an offline CLI helper and not part of the web runtime.
