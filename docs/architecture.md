# Lashara — System Architecture & Component Boundaries

---

## 1. System Overview & Component Boundaries

```text
┌─────────────────────────────────────────────────────────┐
│              Lashara Mobile App (Flutter)               │
│          Package Name: com.lashara.ai                   │
│   MVVM + Riverpod 2.6 + Dio 5.7 + WebSocket Client       │
└──────────────┬───────────────────────────┬──────────────┘
               │ HTTP REST                 │ WebSocket
               ▼                           ▼
┌─────────────────────────────────────────────────────────┐
│                 FastAPI Backend Engine                  │
│       Sole Source of Truth for Business Logic           │
│   - Security & IP Guard      - Guest Session Engine     │
│   - JWT Auth & Google OAuth  - Multi-Provider AI Gateway│
│   - Audit Logging & Telemetry- Rate Limiter (SlowAPI)   │
└──────────────┬───────────────────────────┬──────────────┘
               │ SQLAlchemy ORM            │ SDK Calls
               ▼                           ▼
┌──────────────────────────────┐ ┌────────────────────────┐
│     PostgreSQL Database      │ │      AI Providers      │
│  Migrations 001-016 (Alembic)│ │ Google Gemini / OpenAI │
└──────────────────────────────┘ └────────────────────────┘
               ▲
               │ REST API (Admin Endpoints)
┌──────────────┴──────────────────────────────────────────┐
│                 Next.js Admin Panel                     │
│    Remote Config, AI Telemetry, Character Catalog,      │
│     IP Ban Manager, Audit Logs, CSV Data Exporter       │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Component Roles & Guarantees

### 1. FastAPI Backend (`backend/`)
- **Role**: Source of truth for authentication, access control, guest limits, character availability, memory context assembly, and AI provider calls.
- **Rule**: Clients (Flutter / Admin) NEVER directly access AI APIs or PostgreSQL. All logic passes through FastAPI endpoints.

### 2. Flutter Mobile Application (`mobile/`)
- **Role**: Native client user interface for Android and iOS (`com.lashara.ai`).
- **State Management**: **Riverpod 2.6**. State is managed in ViewModels/Notifiers. No GetX, Provider, or Bloc.
- **Data Access**: UI widgets consume Repositories, which wrap `DioClient` or `ChatWebSocketClient`.

### 3. Next.js Admin Panel (`admin/`)
- **Role**: Operational management console for superusers.
- **Capabilities**: Remote app configuration, AI model switching, kill-switch toggle, character creation, audit log inspection, IP banning, CSV telemetry data export.

---

## 3. Communication Protocols

1. **REST API (`/api/v1`)**:
   - Base URL: `http://localhost:8000/api/v1` (Emulator: `http://10.0.2.2:8000/api/v1`).
   - Authentication: `Authorization: Bearer <access_token>` or `X-Guest-Token: <guest_token>`.
2. **WebSocket Streaming (`/api/v1/ws/conversations/{id}`)**:
   - URL: `ws://localhost:8000/api/v1/ws/conversations/{id}?token=<jwt_token>`.
   - Framing: Emits JSON chunks (`{"type": "chunk", "content": "..."}`, `{"type": "done"}`, `{"type": "error"}`).
