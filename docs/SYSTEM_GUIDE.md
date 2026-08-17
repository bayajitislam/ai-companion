# 📘 System Architecture & Developer Handover Guide
## Lashara — Anime AI Characters Platform

---

## 📌 Executive Overview

**Lashara — Anime AI Characters** is a production-ready, full-stack AI companion platform featuring **Lashara** (a romantic, flirty girlfriend-type anime character) as the featured guest companion. 

This document serves as the **master handover documentation** for human developers, DevOps engineers, and AI coding assistants working on this repository.

---

## 🏗️ Repository & Directory Structure

```text
ai-companion/
├── admin/                         # Next.js 15 Admin Dashboard App Router
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx           # LuxAuto Dark Glassmorphic Dashboard
│   │   │   ├── config/page.tsx    # Remote Security & Config Vault UI
│   │   │   ├── characters/page.tsx# AI Character Catalog Management
│   │   │   ├── users/page.tsx     # User & VIP Membership Management
│   │   │   └── logs/page.tsx      # System Error & Audit Logs
│   │   ├── components/            # UI Glass Cards, Switches, Skeletons
│   │   └── lib/api.ts             # Axios API Client & TypeScript Types
│   ├── package.json
│   └── next.config.ts
├── backend/                       # FastAPI Python 3.14 Async Backend
│   ├── app/
│   │   ├── api/v1/endpoints/
│   │   │   └── admin/             # Analytics, Config, Characters, Funnels
│   │   ├── core/                  # Security JWT, Config, Env Helper
│   │   ├── models/                # SQLAlchemy Async Database Models
│   │   ├── schemas/               # Pydantic V2 Request/Response Models
│   │   └── services/              # Gemini AI Service, Audit Logs, IP Guard
│   ├── tests/                     # Async Pytest Integration Test Suite (58 Tests)
│   ├── .env                       # Environment Secret Variables (Source of Truth)
│   └── pytest.ini
├── docs/                          # Master Technical Documentation
│   └── SYSTEM_GUIDE.md
└── mobile/                        # Flutter V1 Cross-Platform Mobile App (Planned)
```

---

## 🔒 Environment & Configuration Architecture

### 1. Pure `.env` File Engine (Zero DB Secrets Rule)
- **Source of Truth**: 100% of provider API keys, Google Client IDs, SMTP passwords, and CDN credentials are stored in `backend/.env`.
- **Zero Secrets in PostgreSQL**: No secrets or API keys are written to PostgreSQL database tables. Legacy secret columns in `app_config` table are set to `NULL`.
- **Dynamic Real-Time Parsing**: `GET /api/v1/admin/config` parses `backend/.env` directly on every request (`dotenv_values(".env")`). Manual changes to `.env` reflect on the Admin Dashboard instantly without restarting `uvicorn`.
- **Admin UI Sync**: When updating keys in the Admin UI (`/config`), `update_env_variable()` writes the key directly into `backend/.env` and reloads runtime settings.

---

## 📊 Admin Dashboard Features & UI Guidelines

1. **LuxAuto Dark Glassmorphic Design**:
   - Dark background: `#0B0C11`
   - Translucent glass cards: `backdrop-blur-xl bg-[#13141F]/80 border border-white/[0.08]`
   - Golden radial glows & golden inline SVG sparklines (`#F59E0B`)

2. **Header Bar**:
   - **Real-Time Clock**: Live ticking clock updating every second (`HH:MM:SS AM/PM`).
   - **Super User Badge**: Golden crown badge (`👑 Super User`).

3. **Live Analytics & Trends (`GET /api/v1/admin/analytics/trends`)**:
   - Time-series data points aggregated directly from PostgreSQL `users`, `guest_sessions`, and `messages` tables.
   - Interactive acquisition growth chart with fluid cursor tracking and hover callout overlays.

4. **Guest Conversion Funnel & 2x2 Grid**:
   - 4-stage stepper: `Step 1 Visitors ➔ Step 2 Chat ➔ Step 3 Gate ➔ Step 4 Account Created`.
   - 2x2 Grid stats: `Today`, `7 Days`, `30 Days`, `Trial Replies`.

5. **Dedicated Guest Sessions Tab (`/users`)**:
   - Displays all anonymous guest trial sessions alongside registered accounts.

---

## 🧪 Testing & Quality Assurance

- **Backend Pytest Integration Suite**:
  ```bash
  cd backend
  .venv\Scripts\python.exe -m pytest
  ```
  *Result*: **`58 passed in ~6.5s`** (100% clean).

- **Next.js Production Static Build**:
  ```bash
  cd admin
  npx next build
  ```
  *Result*: **`11/11 static pages compiled 100% clean`**.

---

## 📜 Mandatory Git & Contribution Rules

1. **Author Identity**: `Bayajit Islam <realbayajitislam@gmail.com>`
2. **Commit Permission**: **NEVER** run `git commit` or `git push` without explicit user permission.
3. **Mobile Scope**: Do **NOT** stage or commit files inside `mobile/` unless specifically instructed by the user.
4. **FastAPI Authority**: FastAPI is the source of truth for all business logic, quotas, security, and authorization.
