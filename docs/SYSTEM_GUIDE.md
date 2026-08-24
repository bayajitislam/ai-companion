# 📘 System Architecture & Developer Handover Guide
## Lashara — Anime AI Characters Platform

> **Target Version:** V1.0.0 (Release QA Complete)  
> **Source of Truth:** Codebase (`backend/`, `admin/`, `lashara/`)  
> **Database Revision:** Alembic Revision 027

---

## 📌 Executive Overview

**Lashara — Anime AI Characters** (`com.lashara.ai`) is a hardened, production-ready full-stack AI companion platform featuring:
- **FastAPI Async Backend**: High-throughput REST and streaming WebSocket API with multi-provider AI gateway, RevenueCat webhook processor, and SlowAPI rate limiting.
- **Admin Control Vault**: Next.js 15 App Router dashboard with live telemetry, model cost accounting, character approval queue, and IP defense.
- **Lashara Flutter Mobile App**: Cross-platform client for iOS & Android with dark glassmorphic UI, Riverpod state management, Dio networking, and WebSocket streaming chat.

---

## 🏗️ Repository & Directory Structure

```text
ai-companion/
├── backend/                       # FastAPI Python 3.11+ Async Backend
│   ├── app/
│   │   ├── api/v1/endpoints/      # 14 Router Modules (/health, /auth, /guest, /me, /characters, etc.)
│   │   ├── core/                  # Security, Argon2id, JWT, IP Guard, Settings
│   │   ├── models/                # SQLAlchemy 2.x Database Models
│   │   ├── schemas/               # Pydantic V2 Request & Response Schemas
│   │   └── services/              # AI Gateway, PaymentService, FCMService, AuditService
│   ├── tests/                     # 236 Pytest Unit & Integration Tests (100% Passing)
│   ├── alembic/                   # Database Migrations (Revision 001 - 027)
│   └── scripts/                   # Migration verification and backup scripts
├── admin/                         # Next.js 15+ Admin Dashboard (App Router)
│   ├── src/app/                   # App Router Pages (dashboard, config, characters, users, logs)
│   └── src/components/            # Dark glassmorphic components, live header clock
├── docs/                          # Authoritative System Documentation & Decision Records
├── AGENTS.md                      # Mandatory AI Agent Engineering Constitution
└── README.md                      # Root documentation and quickstart

lashara/                           # Flutter 3.27+ Cross-Platform Mobile Client
├── lib/
│   ├── config/                    # Routes, Theme, AppPalette
│   ├── core/                      # Dio client, AuthStorage, UserProvider, RevenueCatService, FCM
│   └── features/                  # Auth, Splash, Home, Chats, Premium, Profile, Favorites, Create
└── test/                          # Flutter unit & widget tests
```

---

## 🔒 Configuration & Secrets Management

- **Zero DB Secrets Rule**: 100% of provider API keys, Google Client IDs, SMTP passwords, and RevenueCat webhook secrets remain strictly server-side in `backend/.env`.
- **Dynamic Configuration Sync**: Remote app config (`/api/v1/config/app`) exposes safe public parameters (ad frequency, guest limit, kill switch) without leaking backend secrets.
- **Admin Env Inspector**: `/api/v1/admin/config/env-status` returns boolean flags indicating whether required production secrets are configured without exposing their raw values.

---

## 🧪 Verification & QA Commands

```bash
# 1. Backend Pytest Suite (236 tests)
cd backend
.\.venv\Scripts\pytest -v

# 2. Database Migration Verification
.\.venv\Scripts\python scripts/verify_migrations.py

# 3. Flutter Analysis and Tests
cd ../lashara
flutter analyze
flutter test

# 4. Admin Production Static Build
cd ../ai-companion/admin
npm run build
```
