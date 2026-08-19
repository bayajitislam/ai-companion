# Lashara — Anime AI Companions Platform

> **Tagline:** *Meet someone worth talking to.*

Lashara is a multi-platform AI anime companion ecosystem featuring a **FastAPI backend**, **Next.js Admin Control Panel**, and **Flutter Cross-Platform Mobile Application**.

---

## Project Structure

```text
ai-companion/
├── backend/       # FastAPI REST API, WebSocket Server, SQLAlchemy & Alembic
├── admin/         # Next.js 14+ (App Router) Admin Dashboard
├── mobile/        # Lashara Flutter Mobile Application (com.lashara.ai)
├── docs/          # Project documentation & source-of-truth files
│   ├── features/  # Feature specifications (Guest, Chat, Monetization, etc.)
│   ├── decisions/ # Architecture Decision Records (ADRs) & Evolution history
│   └── archive/   # Historical and deprecated planning specifications
├── AGENTS.md      # Permanent AI engineering rules and authority order
└── README.md      # Root documentation directory
```

---

## Documentation Quick Links & Hierarchy

A new developer or AI assistant should navigate the documentation in this order:

1. [`README.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/README.md) — This root overview file.
2. [`AGENTS.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/AGENTS.md) — Mandatory engineering rules and authority hierarchy.
3. [`docs/PROJECT_STATE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/PROJECT_STATE.md) — Single source of truth for current project state & active milestones.
4. [`docs/ARCHITECTURE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/ARCHITECTURE.md) — System design, boundaries, and communication protocols.
5. [`docs/API_CONTRACT.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/API_CONTRACT.md) — Complete endpoint reference.
6. [`docs/DATABASE.md`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/docs/DATABASE.md) — Database schema models & Alembic migrations (001-016).

---

## Core Capabilities

- **1-Click Guest Trial Chat**: Instant guest session creation without registration, enforced by backend limiters and registration conversion prompts.
- **Real-Time WebSocket Chat**: Token-by-token streaming AI chat responses (`/api/v1/ws/conversations/{id}`).
- **Multi-Provider AI Gateway**: Dynamic fallback between Google Gemini and OpenAI with server-side rate limits and model parameters.
- **Admin Control Panel**: Full remote system configuration, character creation, telemetry logs, IP banning, and AdMob frequency controls.
- **Lashara Mobile App**: Flutter 3.27+ app featuring dark glassmorphism theme, Riverpod state management, and Dio networking.

---

## Technical Stack Summary

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy, Alembic, Pydantic, SlowAPI, Uvicorn |
| **Admin** | Next.js 14+ (App Router), React, TypeScript, TailwindCSS |
| **Mobile** | Flutter 3.27+, Dart, Riverpod 2.6, Dio 5.7, WebSocket, GoRouter |
| **Database** | PostgreSQL / SQLite (Development) |
| **AI Providers** | Google Gemini (Primary), OpenAI (Fallback / Multi-Provider) |
