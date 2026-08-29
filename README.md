# Lashara — Anime AI Characters Platform

> **Tagline:** *Meet someone worth talking to.*

Lashara is a production-hardened, high-performance anime AI companion platform consisting of an asynchronous **FastAPI backend**, an enterprise **Next.js 15 Admin Vault**, and a cross-platform **Flutter mobile application**.

---

## 🏗️ Architecture & Repository Structure

```text
ai-companion/
├── backend/       # FastAPI REST API & WebSocket server (SQLAlchemy 2.x, Alembic, Pydantic v2)
├── admin/         # Next.js 15+ (App Router) Admin Operator Vault (TypeScript, TailwindCSS)
├── landing/       # Next.js 15+ (App Router) Public Consumer Landing Page (TypeScript, TailwindCSS)
├── docs/          # Authoritative system documentation & architecture decision records
├── AGENTS.md      # Permanent AI engineering rules, authority hierarchy & trust boundaries
└── README.md      # Project overview and quickstart guide

lashara/ (mobile)  # Flutter 3.27+ Cross-Platform Mobile Client (com.lashara.ai, Riverpod 2.6, Dio 5.7)
```

---

## 💻 Technology Stack

| Layer | Technologies | Primary Capabilities |
|---|---|---|
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, SlowAPI, Uvicorn | High-throughput async REST & WebSocket, AI Gateway, RevenueCat Webhook validation, Alembic migrations |
| **Admin** | Next.js 15+ (App Router), React 19, TypeScript, TailwindCSS | Real-time telemetry, model cost accounting, character approval queue, IP defense ban manager, kill switch |
| **Mobile** | Flutter 3.27+, Dart, Riverpod 2.6, Dio 5.7, GoRouter, `purchases_flutter`, FCM | Dark glassmorphic theme, MVVM + Repository, WebSocket token streaming, secure auth token storage |
| **Database** | PostgreSQL 17 / SQLite (Dev/Test) | Row-level locking for quotas, Alembic revision 027, transaction logs |
| **AI Gateway** | Google Gemini 2.5 Flash (Primary), OpenAI GPT-4o-mini (Fallback) | Token accounting, cost tracking, kill-switch safety, server-authoritative provider selection |
| **Monetization** | RevenueCat SDK & Authenticated Webhook | Server-authoritative VIP entitlement, SKU whitelisting, idempotent subscription lifecycle |

---

## 🚀 Core Capabilities

- **1-Click Guest Trial Chat**: Instant guest trial session with featured companion guarded by IP rate limits and guest conversion tracking.
- **Real-Time WebSocket Streaming**: Token-by-token streaming AI chat responses (`/api/v1/ws/conversations/{id}`).
- **Multi-Provider AI Gateway**: Intelligent dynamic fallback between Gemini and OpenAI with production kill switch and daily capacity enforcement.
- **RevenueCat Server-Authoritative VIP**: Complete subscription lifecycle (purchase, renewal, cancellation grace period, refund/billing issue revocation).
- **Admin Control Vault**: Live user management, character catalog moderation, prompt safety inspection, IP defense, and revenue analytics.

---

## ⚡ Quick Start & Development

### 1. Backend Service
```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation: `http://localhost:8000/docs` | Health Probe: `http://localhost:8000/api/v1/health`

### 2. Admin Control Vault
```bash
cd admin
npm install
npm run dev
```
Admin Dashboard: `http://localhost:3000`

### 3. Public Consumer Landing Page
```bash
cd landing
npm install
npm run dev
```
Landing Page: `http://localhost:3001`

### 4. Flutter Mobile Application
```bash
cd ../lashara
flutter pub get
flutter run
```

---

## 🧪 Testing & Verification

Run the full verification suite across all layers:

```bash
# 1. Backend Pytests (383 tests, 100% passing)
cd backend
.\.venv\Scripts\pytest -v

# 2. Database Migration Verification (Revision 036)
.\.venv\Scripts\python scripts/verify_migrations.py

# 3. Flutter Analyze & Unit/Widget Tests (35/35 passing)
cd ../lashara
flutter analyze
flutter test

# 4. Admin Production Build (22/22 static routes)
cd ../ai-companion/admin
npm.cmd run build

# 5. Landing Page Production Build (6/6 static routes)
cd ../landing
npm.cmd run build
```

---

## 📱 Android Production Build Instructions

To generate release builds for the Google Play Store with custom environment variables:

```bash
cd lashara

# Build release Android App Bundle (AAB) for Google Play Console:
flutter build appbundle --release --dart-define=API_BASE_URL=https://lashara.lotsofnetwork.com

# Build standalone release APK:
flutter build apk --release --dart-define=API_BASE_URL=https://lashara.lotsofnetwork.com
```

---

## ⚙️ Scalability & Distributed Deployment

- **Single Worker (V1 Default)**: Concurrency management and sliding-window rate limiters run in-memory via Python asyncio primitives.
- **Horizontal Multi-Worker / Multi-Container Scaling**: Configure `REDIS_URL=redis://:password@host:6379/0` in `backend/.env`. The backend automatically switches to Redis atomic counters (`INCRBY`/`DECRBY`) and sorted sets (`ZADD`/`ZREMRANGEBYSCORE`) for cluster-wide concurrency and rate-limit synchronization.

---

## 📖 Key Documentation

- [`docs/PROJECT_STATE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/PROJECT_STATE.md) — Current V1 release status, verified test metrics & milestone log.
- [`docs/ARCHITECTURE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/ARCHITECTURE.md) — Complete full-stack system architecture, trust boundaries & component interaction.
- [`docs/API_CONTRACT.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/API_CONTRACT.md) — Comprehensive `/api/v1` REST, WebSocket & Webhook endpoint contract.
- [`docs/DATABASE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/DATABASE.md) — Database schema, Alembic migration 027, index design & models.
- [`docs/DESIGN_SYSTEM.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/DESIGN_SYSTEM.md) — Mobile glassmorphism design tokens & Admin LuxAuto dark theme.
- [`docs/DEPLOYMENT.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/DEPLOYMENT.md) — Production Docker Compose, environment configuration & secrets guide.
- [`docs/REVENUECAT_SETUP.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/REVENUECAT_SETUP.md) — RevenueCat IAP configuration and server-authoritative webhook trust model.
- [`AGENTS.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/AGENTS.md) — Mandatory AI agent engineering rules and authority order.
