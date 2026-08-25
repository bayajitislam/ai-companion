# Lashara — Production DevOps & Deployment Guide (`DEPLOYMENT.md`)

This guide provides step-by-step instructions for deploying the **Lashara FastAPI Backend** and **Next.js Admin Console** to a production VPS server (Ubuntu 24.04 LTS / Docker / NGINX / Cloudflare).

---

## 🏗️ Production Infrastructure Topology

```text
                           Internet / Mobile Clients
                                      │
                                      ▼
                         ┌──────────────────────────┐
                         │    Cloudflare / DNS      │
                         │  (WAF, DDoS Protection)  │
                         └────────────┬─────────────┘
                                      │ HTTPS / WSS
                                      ▼
                         ┌──────────────────────────┐
                         │   NGINX / Caddy Proxy    │
                         │  (TLS Term, Port 443)    │
                         └─────┬──────────────┬─────┘
                               │              │
           http://127.0.0.1:8000 │              │ http://127.0.0.1:3000
                               ▼              ▼
                        ┌────────────┐  ┌────────────┐
                        │   FastAPI  │  │ Next.js 15 │
                        │  Backend   │  │ Admin UI   │
                        └─────┬──────┘  └────────────┘
                              │ Private Network
                              ▼
                        ┌────────────┐
                        │ PostgreSQL │
                        │ 16 Database│
                        └────────────┘
```

---

## 🚀 Deployment Option A: Docker Compose (Recommended)

### 1. Production `docker-compose.yml`
Place `docker-compose.yml` in the project root:

```yaml
version: "3.8"

services:
  postgres:
    image: postgres:16-alpine
    container_name: lashara-postgres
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
    container_name: lashara-backend
    restart: always
    environment:
      ENVIRONMENT: production
      DATABASE_URL: postgresql+asyncpg://${POSTGRES_USER:-ai_companion}:${POSTGRES_PASSWORD:-SuperSecureDbPassword2026!}@postgres:5432/${POSTGRES_DB:-ai_companion}
      SECRET_KEY: ${SECRET_KEY}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-SuperSecureDbPassword2026!}
      FIRST_SUPERUSER_EMAIL: ${FIRST_SUPERUSER_EMAIL:-admin@yourdomain.com}
      FIRST_SUPERUSER_PASSWORD: ${FIRST_SUPERUSER_PASSWORD:-SuperSecureAdminPassword2026!}
      REVENUECAT_WEBHOOK_SECRET: ${REVENUECAT_WEBHOOK_SECRET}
      GEMINI_API_KEY: ${GEMINI_API_KEY}
      TRUSTED_PROXIES: '["127.0.0.1", "::1"]'
      TRUST_ALL_PROXIES: "false"
      BACKEND_CORS_ORIGINS: '["https://admin.yourdomain.com"]'
    ports:
      - "127.0.0.1:8000:8000"
    volumes:
      - backend_uploads:/app/uploads
    depends_on:
      postgres:
        condition: service_healthy

  admin:
    build:
      context: ./admin
      dockerfile: Dockerfile
    container_name: lashara-admin
    restart: always
    environment:
      NEXT_PUBLIC_API_BASE_URL: https://api.yourdomain.com/api/v1
    ports:
      - "127.0.0.1:3000:3000"
    depends_on:
      - backend

volumes:
  pgdata:
  backend_uploads:
```

### 2. Run Container Cluster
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
CREATE USER ai_companion WITH PASSWORD 'YourSuperSecureDbPassword2026!';
GRANT ALL PRIVILEGES ON DATABASE ai_companion TO ai_companion;
\q
```

### 3. Deploy FastAPI Backend with Systemd
#### A. Environment Configuration (`/var/www/lashara/backend/.env`)
```ini
ENVIRONMENT=production
PROJECT_NAME="Lashara — Anime AI Characters API"
DATABASE_URL=postgresql+asyncpg://ai_companion:YourSuperSecureDbPassword2026!@localhost:5432/ai_companion
POSTGRES_PASSWORD=YourSuperSecureDbPassword2026!
SECRET_KEY=98f1e2d3c4b5a67890123456789abcdef0123456789abcdef0123456789abcdef
FIRST_SUPERUSER_EMAIL=admin@yourdomain.com
FIRST_SUPERUSER_PASSWORD=YourSuperSecureAdminPassword2026!
REVENUECAT_WEBHOOK_SECRET=YourSuperSecureWebhookSecret2026!
GEMINI_API_KEY=AIzaSyYourProductionGeminiKeyHere
TRUSTED_PROXIES=["127.0.0.1", "::1"]
TRUST_ALL_PROXIES=false
BACKEND_CORS_ORIGINS=["https://admin.yourdomain.com"]
```

> ⚠️ **Fail-Fast Production Validation**: In production mode (`ENVIRONMENT=production`), `validate_production_secrets` will immediately abort startup if `SECRET_KEY`, `POSTGRES_PASSWORD`, `DATABASE_URL`, `FIRST_SUPERUSER_PASSWORD`, or `REVENUECAT_WEBHOOK_SECRET` are missing or contain insecure defaults, or if `TRUST_ALL_PROXIES` is set to `true`.

#### B. Run Migrations & Initialize Superuser
```bash
cd /var/www/lashara/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python scripts/init_admin.py
```

#### C. Systemd Service File (`/etc/systemd/system/lashara-backend.service`)
```ini
[Unit]
Description=Lashara FastAPI Backend Service
After=network.target postgresql.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/lashara/backend
ExecStart=/var/www/lashara/backend/.venv/bin/gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 1 -b 127.0.0.1:8000 --timeout 300
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start backend service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable lashara-backend
sudo systemctl start lashara-backend
```

---

### 4. Deploy Next.js Admin Dashboard with Systemd
#### A. Build Next.js Production Bundle
```bash
cd /var/www/lashara/admin
npm install
NEXT_PUBLIC_API_BASE_URL=https://api.yourdomain.com/api/v1 npm run build
```

#### B. Systemd Service File (`/etc/systemd/system/lashara-admin.service`)
```ini
[Unit]
Description=Lashara Next.js Admin Dashboard
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/lashara/admin
ExecStart=/usr/bin/npm start -- -p 3000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start admin service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable lashara-admin
sudo systemctl start lashara-admin
```

---

### 5. Production NGINX Reverse Proxy Configuration

Create `/etc/nginx/sites-available/lashara`:
```nginx
# Rate Limiting Zones (Infrastructure Layer)
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
limit_conn_zone $binary_remote_addr zone=addr_limit:10m;

# 1. FastAPI Backend & WebSocket Proxy
server {
    server_name api.yourdomain.com;
    listen 80;
    return 301 https://$host$request_uri;
}

server {
    server_name api.yourdomain.com;
    listen 443 ssl http2;

    # SSL Certificate Configuration (Certbot / Custom)
    ssl_certificate /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # Request Body Size Protection
    client_max_body_size 10M;

    # Global Security Headers
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "geolocation=(), camera=(), microphone=()" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Rate Limiting & Concurrency Controls
    limit_req zone=api_limit burst=20 nodelay;
    limit_conn addr_limit 10;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;

        # WebSocket Upgrade Headers (wss:// Support)
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # Client IP and Host Propagation
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Disable Response Buffering (Critical for SSE & Token-by-Token Streaming)
        proxy_buffering off;
        proxy_cache off;

        # AI Generation Timeouts (Prevent Premature Termination During Deep Inference)
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
        proxy_connect_timeout 60s;
    }
}

# 2. Next.js Admin Dashboard Proxy
server {
    server_name admin.yourdomain.com;
    listen 80;
    return 301 https://$host$request_uri;
}

server {
    server_name admin.yourdomain.com;
    listen 443 ssl http2;

    ssl_certificate /etc/letsencrypt/live/admin.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/admin.yourdomain.com/privkey.pem;

    client_max_body_size 5M;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable NGINX site & obtain HTTPS SSL certificates:
```bash
sudo ln -s /etc/nginx/sites-available/lashara /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx -d api.yourdomain.com -d admin.yourdomain.com
```

---

## ⚡ Worker & Scaling Model

### Current Single-Instance Model (V1 Recommended)
- **Architecture**: 1 server, 1 container / process manager, 1 Uvicorn/Gunicorn worker.
- **Process-Local State**: In-memory rate limiting (`slowapi`), in-memory IP ban cache (`IPGuardMiddleware`), and atomic database locks (`with_for_update`) for daily quota reservation.
- **Redis Status**: `NOT REQUIRED FOR CURRENT SINGLE-INSTANCE DEPLOYMENT`

### Horizontal Scaling Multi-Node Architecture (Future V2)
- When expanding to multiple backend instances behind a Load Balancer:
  - **Shared Rate Limiting**: Requires Redis backend for `slowapi` (`limiter = Limiter(..., storage_uri="redis://redis:6379")`).
  - **Shared Concurrency Limiting**: Requires distributed Redis lock / semaphore.
  - **WebSocket Session Stickiness**: Requires sticky sessions or Redis Pub/Sub for cross-node event broadcasting.
- **Redis Status for Multi-Node**: `REQUIRED BEFORE HORIZONTAL SCALING`

---

## 🔒 Database & Network Security

1. **PostgreSQL Network Isolation**:
   - PostgreSQL port `5432` must **NEVER** be bound to `0.0.0.0` or exposed to the public internet.
   - Bind strictly to `127.0.0.1:5432` on localhost or inside a private Docker bridge network (`pgdata` isolated).
2. **Server Firewall Configuration (`ufw`)**:
   ```bash
   sudo ufw default deny incoming
   sudo ufw default allow outgoing
   sudo ufw allow 22/tcp comment 'SSH'
   sudo ufw allow 80/tcp comment 'HTTP Let's Encrypt'
   sudo ufw allow 443/tcp comment 'HTTPS API & Admin'
   sudo ufw enable
   ```
3. **Outbound Traffic Allowance**:
   - Backend $\rightarrow$ Google Gemini API (`generativelanguage.googleapis.com:443`)
   - Backend $\rightarrow$ Firebase Cloud Messaging (`fcm.googleapis.com:443`)
   - Backend $\rightarrow$ RevenueCat API (`api.revenuecat.com:443`)

---

## 💾 Operations, Backups & Disaster Recovery

### 1. Database Backup Command
```bash
python scripts/backup_db.py /var/backups/lashara_$(date +%Y%m%d_%H%M%S).sql
```

### 2. Backup Integrity Verification
```bash
python scripts/verify_backup.py
```
Validates that the generated backup can be cleanly restored into an isolated verification database without touching production tables. Reports `BACKUP VERIFIED`.

### 3. Migration Verification
```bash
python scripts/verify_migrations.py
```
Reports `MIGRATION STATUS: VERIFIED (UP-TO-DATE)` when database matches Alembic revision head.

### 4. Health & Readiness Probes
- **Liveness Probe**: `GET /api/v1/health/liveness` (returns HTTP 200 `{"status": "ok"}`)
- **Readiness Probe**: `GET /api/v1/health/readiness` (returns HTTP 200 when PostgreSQL is connected, or HTTP 503 if database is disconnected; never leaks secrets)

---

## 📋 Production Deployment Checklist

### Pre-Deployment
- [ ] `ENVIRONMENT=production` set in `.env`
- [ ] Strong `SECRET_KEY` (minimum 32 random hex characters) configured
- [ ] Strong `POSTGRES_PASSWORD` and `DATABASE_URL` configured
- [ ] Strong `FIRST_SUPERUSER_PASSWORD` configured
- [ ] `REVENUECAT_WEBHOOK_SECRET` configured
- [ ] `TRUST_ALL_PROXIES=false` and `TRUSTED_PROXIES=["127.0.0.1", "::1"]` set
- [ ] `BACKEND_CORS_ORIGINS` set to explicit admin domains
- [ ] Port `5432` verified bound to `127.0.0.1` (not public)
- [ ] SSL/TLS certificate installed for `api.yourdomain.com` and `admin.yourdomain.com`

### Deployment
- [ ] Pull latest verified git revision
- [ ] Run database migrations: `alembic upgrade head`
- [ ] Start services via Systemd or Docker Compose
- [ ] Verify readiness probe: `curl -f https://api.yourdomain.com/api/v1/health/readiness`

### Post-Deployment Verification (Smoke Test)
- [ ] Register new user & verify login JWT token issuance
- [ ] Start conversation with free companion & receive streamed AI response
- [ ] Verify daily quota count decreases by 1
- [ ] Test rewarded ad bonus claim (+5 messages)
- [ ] Test RevenueCat webhook authentication (reject unauthenticated, accept valid secret)
- [ ] Access Admin panel with superuser credentials & inspect telemetry
