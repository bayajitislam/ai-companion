# Luma — Production DevOps & Deployment Guide (`DEPLOYMENT.md`)

This guide provides step-by-step instructions for deploying the **Luma FastAPI Backend** and **Next.js Admin Console** to a production VPS server (Ubuntu 24.04 LTS / Docker / NGINX / Cloudflare).

---

## 🏗️ Production Infrastructure Topology

```text
                           Internet / Clients
                                   │
                                   ▼
                      ┌──────────────────────────┐
                      │    Cloudflare / DNS      │
                      │  (WAF, DDoS Protection)  │
                      └────────────┬─────────────┘
                                   │
                                   ▼
                      ┌──────────────────────────┐
                      │  NGINX Reverse Proxy     │
                      │  (HTTPS SSL, Port 443)   │
                      └─────┬──────────────┬─────┘
                            │              │
        http://127.0.0.1:8000 │              │ http://127.0.0.1:3000
                            ▼              ▼
                     ┌────────────┐  ┌────────────┐
                     │   FastAPI  │  │ Next.js 15 │
                     │  Backend   │  │ Admin UI   │
                     └─────┬──────┘  └────────────┘
                           │
                           ▼
                     ┌────────────┐
                     │ PostgreSQL │
                     │ 16 Database│
                     └────────────┘
```

---

## 🚀 Deployment Option A: Docker Compose (Recommended)

### 1. Production `docker-compose.yml`
Create `docker-compose.yml` in the project root:

```yaml
version: "3.8"

services:
  postgres:
    image: postgres:16-alpine
    container_name: luma-postgres
    restart: always
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-ai_companion}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-SuperSecureDbPassword2026!}
      POSTGRES_DB: ${POSTGRES_DB:-ai_companion}
    ports:
      - "127.0.0.1:5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ai_companion -d ai_companion"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: luma-backend
    restart: always
    environment:
      ENVIRONMENT: production
      DATABASE_URL: postgresql+asyncpg://${POSTGRES_USER:-ai_companion}:${POSTGRES_PASSWORD:-SuperSecureDbPassword2026!}@postgres:5432/${POSTGRES_DB:-ai_companion}
      SECRET_KEY: ${SECRET_KEY}
      TRUSTED_PROXIES: '["127.0.0.1", "::1"]'
      TRUST_ALL_PROXIES: "false"
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      postgres:
        condition: service_healthy

  admin:
    build:
      context: ./admin
      dockerfile: Dockerfile
    container_name: luma-admin
    restart: always
    environment:
      NEXT_PUBLIC_API_BASE_URL: https://api.yourdomain.com/api/v1
    ports:
      - "127.0.0.1:3000:3000"
    depends_on:
      - backend

volumes:
  pgdata:
```

### 2. Run Docker Container Cluster
```bash
docker compose up -d --build
```

---

## 🛠️ Deployment Option B: Native VPS (Systemd + NGINX + Certbot)

### 1. Server Environment Setup (Ubuntu 24.04 LTS)
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv postgresql postgresql-contrib nginx certbot python3-certbot-nginx
```

### 2. Configure Production Database & User
```bash
sudo -u postgres psql
```
```sql
CREATE DATABASE ai_companion;
CREATE USER ai_companion WITH PASSWORD 'SuperSecureDbPassword2026!';
GRANT ALL PRIVILEGES ON DATABASE ai_companion TO ai_companion;
\q
```

### 3. Deploy FastAPI Backend with Systemd
#### A. Environment File (`/var/www/lashara/backend/.env`)
```ini
ENVIRONMENT=production
PROJECT_NAME="Lashara AI Companion"
DATABASE_URL=postgresql+asyncpg://ai_companion:YourSuperSecureDbPassword2026!@localhost:5432/ai_companion
POSTGRES_PASSWORD=YourSuperSecureDbPassword2026!
SECRET_KEY=98f1e2d3c4b5a67890123456789abcdef0123456789abcdef0123456789abcdef
FIRST_SUPERUSER_EMAIL=admin@yourdomain.com
FIRST_SUPERUSER_PASSWORD=YourSuperSecureAdminPassword2026!
TRUSTED_PROXIES=["127.0.0.1", "::1"]
TRUST_ALL_PROXIES=false
```

> ⚠️ **Fail-Fast Production Validation**: In production mode (`ENVIRONMENT=production`), the backend validator (`validate_production_secrets`) will fail fast on startup if `SECRET_KEY`, `POSTGRES_PASSWORD`, `DATABASE_URL`, or `FIRST_SUPERUSER_PASSWORD` contain insecure defaults or unsupplied keys.

#### B. Run Migrations & Initialize Superuser
```bash
cd /var/www/luma/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python scripts/init_admin.py
```

#### C. Systemd Service File (`/etc/systemd/system/luma-backend.service`)
```ini
[Unit]
Description=Luma FastAPI Backend Service
After=network.target postgresql.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/luma/backend
ExecStart=/var/www/luma/backend/.venv/bin/gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 4 -b 127.0.0.1:8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start backend service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable luma-backend
sudo systemctl start luma-backend
```

---

### 4. Deploy Next.js Admin Dashboard with Systemd
#### A. Build Next.js Production Bundle
```bash
cd /var/www/luma/admin
npm install
NEXT_PUBLIC_API_BASE_URL=https://api.yourdomain.com/api/v1 npm run build
```

#### B. Systemd Service File (`/etc/systemd/system/luma-admin.service`)
```ini
[Unit]
Description=Luma Next.js Admin Dashboard
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/luma/admin
ExecStart=/usr/bin/npm start -- -p 3000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start admin service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable luma-admin
sudo systemctl start luma-admin
```

---

### 5. NGINX Reverse Proxy & SSL Configuration

Create `/etc/nginx/sites-available/luma`:
```nginx
# FastAPI Backend Proxy Configuration
server {
    server_name api.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}

# Next.js Admin Dashboard Proxy Configuration
server {
    server_name admin.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable NGINX site & HTTPS SSL certificates:
```bash
sudo ln -s /etc/nginx/sites-available/luma /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx -d api.yourdomain.com -d admin.yourdomain.com
```

---

## 🔒 Production Security Checklist

- [x] **Unused Ports Blocked**: Firewall configured (`sudo ufw allow 80`, `sudo ufw allow 443`, `sudo ufw enable`).
- [x] **SSL / HTTPS Active**: Certbot SSL auto-renewal tested (`sudo certbot renew --dry-run`).
- [x] **Secret Keys Rotated**: Unique `SECRET_KEY` and PostgreSQL password generated.
- [x] **Trusted Proxy Header Validation**: `TRUSTED_PROXIES` set to `["127.0.0.1", "::1"]` in `.env` to prevent header spoofing.
- [x] **Automated Database Backup Cron**: Cron job configured running `python scripts/verify_backup.py` daily.

---

## 💾 Production Operations & Disaster Recovery

### 1. Creating a Database Backup
To create a production-safe PostgreSQL database dump:
```bash
python scripts/backup_db.py /path/to/backup.sql
```
This script validates connectivity, exports all public tables (users, characters, conversations, messages, app_configs, guest_sessions, analytics_events, audit_logs, system_error_logs, banned_ips), and exits with status 0 on success or status 1 on failure.

### 2. Backup Restore Verification
To verify backup integrity without touching the production database:
```bash
python scripts/verify_backup.py
```
This script creates a temporary isolated test database, restores the backup dump, verifies alembic version and required tables, performs integrity checks, and drops the temporary database upon completion. Reports `BACKUP VERIFIED` on success.

### 3. Database Migration Status Verification
To verify that the database schema matches the latest Alembic head revision:
```bash
python scripts/verify_migrations.py
```
Reports `MIGRATION STATUS: VERIFIED (UP-TO-DATE)` when head matches database state.

### 4. Health Probes & Monitoring
- **Liveness Probe**: `GET /api/v1/health/liveness` (or `/api/v1/health`)
  Returns HTTP 200 `{"status": "ok", "environment": "production"}` when the FastAPI container process is running.
- **Readiness Probe**: `GET /api/v1/health/readiness`
  Verifies PostgreSQL connection (`SELECT 1`), AI Gateway configuration state, and SMTP configuration without executing paid AI provider calls. Returns HTTP 200 when ready, or HTTP 503 when the database is unavailable.

### 5. Disaster Recovery Runbook
1. **PostgreSQL Connection Failure**:
   - Check container status: `docker compose ps` / `systemctl status postgresql`
   - Inspect backend telemetry logs for `database_connection_error`
   - Health readiness probe will return HTTP 503 while preserving secret masks
2. **Emergency AI Kill Switch Activation**:
   - If AI providers fail or cost spikes occur, toggle `ai_generation_enabled = false` via Admin console (`/api/v1/admin/config`)
   - Immediately blocks all REST, SSE, WebSocket, and Guest chat AI generation with HTTP 503 `"AI generation is temporarily paused by system admin."`
