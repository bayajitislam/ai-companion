# Lashara — Anime AI Companions Platform

> **Tagline:** *Meet someone worth talking to.*

Lashara is a high-performance, multi-platform AI anime companion ecosystem featuring a **FastAPI backend**, **Next.js Admin Control Panel**, and **Flutter Cross-Platform Mobile Application**.

---

## 🏗️ Architecture & Project Structure

```text
ai-companion/
├── backend/       # FastAPI REST API, WebSocket Server, SQLAlchemy 2.x & Alembic
├── admin/         # Next.js 15+ (App Router) Admin Operator Vault
├── mobile/        # Lashara Flutter 3.27+ Mobile App (com.lashara.ai)
├── docs/          # Project source-of-truth documentation
├── AGENTS.md      # Permanent AI engineering rules and authority order
└── README.md      # Root documentation directory
```

---

## 📖 Documentation Directory

- [`AGENTS.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/AGENTS.md) — Mandatory AI engineering rules & authority hierarchy.
- [`docs/PROJECT_STATE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/PROJECT_STATE.md) — Single source of truth for current project state & active milestones.
- [`docs/API_CONTRACT.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/API_CONTRACT.md) — Complete `/api/v1` endpoint specification.
- [`docs/developer_integration_guide.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/developer_integration_guide.md) — Integration setup & environment guide.
- [`docs/DEPLOYMENT.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/DEPLOYMENT.md) — Docker Compose & production deployment guide.

---

## 🚀 Core Capabilities

- **1-Click Guest Trial Chat**: Instant trial session without registration, guarded by IP rate limiters & guest session attribution.
- **Real-Time WebSocket Chat**: Token-by-token streaming AI chat responses (`/api/v1/ws/conversations/{id}`).
- **Multi-Provider AI Gateway**: Intelligent dynamic fallback between Google Gemini and OpenAI with production safety guards.
- **Admin Operator Vault**: Real-time telemetry, model cost reporting, IP banning, character catalog control, and kill-switches.
- **Lashara Mobile App**: Dark glassmorphic theme, Riverpod state management, and Dio networking.

---

## 💻 Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, SlowAPI, Uvicorn |
| **Admin** | Next.js 15+ (App Router), React, TypeScript, TailwindCSS |
| **Mobile** | Flutter 3.27+, Dart, Riverpod 2.6, Dio 5.7, WebSocket (`web_socket_channel`), GoRouter |
| **Database** | PostgreSQL 17 / SQLite (Development) |
| **AI Providers** | Google Gemini (Primary), OpenAI / OpenRouter (Multi-Provider Fallback) |

---

## ⚡ Quick Start with Docker Compose

Ensure Docker is running, then launch all services with a single command:

```bash
docker compose up -d --build
```

Services will start at:
- **Backend API**: `http://localhost:8000` (Docs at `http://localhost:8000/docs`)
- **Admin Dashboard**: `http://localhost:3000`
- **PostgreSQL**: `localhost:5432`
