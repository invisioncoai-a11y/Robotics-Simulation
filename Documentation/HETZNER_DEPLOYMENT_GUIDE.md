# Hetzner Cloud VPS + Namecheap Production Deployment Guide

This guide prepares the **AI630 Robotics & Planning** simulation platform for public HTTPS deployment on an Ubuntu Hetzner VPS using Docker Compose and Caddy automatic TLS, with DNS managed in Namecheap.

> **Important:** Do not modify local development (`docker-compose.yml`). All production isolation lives in [`docker-compose.prod.yml`](../docker-compose.prod.yml), [`deploy/Caddyfile`](../deploy/Caddyfile), and [`.env.prod.example`](../.env.prod.example).

---

## 1. Architecture & Network Security Model

| Component | Public Exposure | Internal Network | Purpose |
|---|---|---|---|
| `caddy` | Ports `80` (HTTP->HTTPS redirect), `443` (HTTPS) | `robotics_internal` | Automatic Let's Encrypt TLS, security headers, reverse proxy (`/api/*` -> `backend:8000`, `/*` -> `frontend:80`) |
| `frontend` | **None** | `robotics_internal` | Built React + Vite static assets served via internal Nginx |
| `backend` | **None** | `robotics_internal` | FastAPI API (`ENABLE_DOCS=false` hides `/docs`, `/redoc`, `/openapi.json` in production) |
| `worker` | **None** | `robotics_internal` | Single dedicated experiment execution owner (`USE_EXTERNAL_WORKER=true`), stale-job recovery on startup |
| `mysql` | **None** | `robotics_internal` | MySQL 8.0 with persistent named volume `mysql_data` |

### Abuse & Resource Controls
1. **Read-only public demonstration preserved:** `GET /api/v1/health`, `/mazes`, `/algorithms`, `/experiments`, `/experiments/{id}/results`, `/traces`, `/export` stay accessible for academic graders and visitors.
2. **Write/compute token guard (`API_ACCESS_TOKEN`):** When `API_ACCESS_TOKEN` is set in `.env.prod`, mutating/compute routes (`POST/PUT/DELETE /api/v1/mazes`, `POST /api/v1/experiments`, `POST /api/v1/experiments/{id}/cancel`) require `X-API-Key: <token>` or `Authorization: Bearer <token>`. No secret is ever compiled into the frontend Vite bundle; authorized operators can store the key dynamically in `localStorage` (`robotics_api_key`) in the browser session or use curl/Postman.
3. **Rate limiting & queue cap:** Per-IP sliding-window write rate limiter (`RATE_LIMIT_RPM=20`), maximum active queued/running jobs cap (`MAX_ACTIVE_EXPERIMENTS=4`), and `1 MiB` payload size limit (`MAX_REQUEST_BYTES=1048576`) protect VPS CPU and memory.

---

## 2. Recommended Hetzner VPS & Namecheap DNS Setup

- **Recommended VPS:** Hetzner `CX22` (2 vCPU, 4 GB RAM, 40 GB NVMe, Ubuntu 24.04 LTS) — sufficient for MySQL 8.0 + NumPy RL training + Vite build.
- **Namecheap DNS Records** (Advanced DNS panel):
  - **Type:** `A Record`, **Host:** `@`, **Value:** `<YOUR_HETZNER_VPS_IPV4>`, **TTL:** `Automatic` (or `300`).
  - Wait for DNS propagation (`dig +short yourdomain.com` or `nslookup yourdomain.com`) before starting Caddy so Let's Encrypt HTTP-01/TLS-ALPN-01 succeeds on first boot.

---

## 3. VPS Provisioning Steps (Ubuntu 24.04 LTS)

```bash
# 1. Harden firewall (allow SSH, HTTP, HTTPS only)
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable

# 2. Install Docker Engine & Docker Compose v2 plugin
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
newgrp docker

# 3. Clone private repository (using deploy key or GitHub PAT)
git clone https://github.com/invisioncoai-a11y/Robotics-Simulation.git
cd Robotics-Simulation

# 4. Configure production environment variables
cp .env.prod.example .env.prod
```

Generate strong secrets and update `.env.prod`:

```bash
openssl rand -hex 24   # Use for MYSQL_PASSWORD
openssl rand -hex 24   # Use for MYSQL_ROOT_PASSWORD
openssl rand -hex 32   # Use for API_ACCESS_TOKEN
nano .env.prod         # Set APP_DOMAIN, ACME_EMAIL, CORS_ORIGINS=["https://<APP_DOMAIN>"]
```

---

## 4. Build, Start, and Verify Production Stack

Validate the Compose configuration before launching:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml config --quiet
```

Start all services in detached mode:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

Verify health, logs, and TLS certificate issuance:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
docker compose --env-file .env.prod -f docker-compose.prod.yml logs --tail=50 caddy backend worker mysql
curl -fsS "https://<APP_DOMAIN>/api/v1/health"
```

Confirm Swagger is restricted (`404`) and write endpoints reject unauthenticated callers (`401`):

```bash
curl -i "https://<APP_DOMAIN>/docs"
curl -i -X POST "https://<APP_DOMAIN>/api/v1/mazes" -H "Content-Type: application/json" -d '{}'
```

Confirm write endpoints succeed with your token:

```bash
curl -fsS "https://<APP_DOMAIN>/api/v1/mazes"
```

---

## 5. Backups, Restore, Upgrades, and Secret Rotation

### Database Backup & Restore (Never run `docker compose down -v`)

```bash
# Backup MySQL database to timestamped gzip archive
source .env.prod
mkdir -p backups
docker exec robotics_mysql_prod mysqldump -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" | gzip > "backups/robotics_lab_$(date +%F_%H%M).sql.gz"

# Restore from backup
gunzip -c backups/robotics_lab_YYYY-MM-DD_HHMM.sql.gz | docker exec -i robotics_mysql_prod mysql -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"
```

### Safe Application Upgrade

```bash
git pull origin main
docker compose --env-file .env.prod -f docker-compose.prod.yml build --pull
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d
```

### Secret Rotation
1. Update `API_ACCESS_TOKEN` in `.env.prod` (`openssl rand -hex 32`).
2. Recreate only the backend container:
   ```bash
   docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --force-recreate backend
   ```
