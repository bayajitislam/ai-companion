# Lashara — Anime AI Characters (Backend & Admin Console)

> **Tagline:** Meet someone worth talking to.  
> **Target Focus:** Male-focused (18+ anime roleplay & waifu companions, flirting, and immersive persona interaction).

An enterprise-grade, high-performance **Anime AI Characters Platform** powered by **FastAPI**, **PostgreSQL**, **Google Gemini 2.5 Flash**, **Multi-Provider AI Gateway**, **Guest Experience & Monetization Engine**, **IP Intrusion Defense System**, and a modern **Next.js 15 SaaS Operator Admin Vault**.

This document serves as the master **API Contract & Architecture Reference** for initializing the **Flutter V1 Mobile Application** and conducting production updates.

---

## 🏗️ Architecture & Technology Stack

```text
┌────────────────────────────────────────────────────────────────────────┐
│                    LASHARA ANIME AI PLATFORM                           │
├────────────────────────────────────────────────────────────────────────┤
│ 1. Flutter Mobile Client:   iOS & Android (Dart, Riverpod, Dio)        │
│ 2. FastAPI Backend:         Async Python 3.14, SQLAlchemy, Alembic     │
│ 3. PostgreSQL Database:     Persistent Chat Rooms, Memory, Guest Store │
│ 4. Unified AI Gateway:      Gemini 2.5, OpenAI GPT-4o, DeepSeek V3/R1  │
│ 5. Guest & AdMob Engine:    Featured Waifu Trial, Funnel Telemetry     │
│ 6. IP Defense System:       FastAPI Middleware, Realtime Blocklist     │
│ 7. Next.js Admin Vault:     React 19, Tailwind CSS, Operator Telemetry │
└────────────────────────────────────────────────────────────────────────┘
```

- **Backend**: FastAPI (Python 3.14), SQLAlchemy 2.0 Async, Alembic Migrations (`016`), Pytest, SlowAPI.
- **Admin Dashboard**: Next.js 15 (App Router), React 19, Tailwind CSS, Lucide Icons.
- **AI Gateway**: Google Gemini 2.5 Flash/Pro, OpenAI GPT-4o/mini, DeepSeek V3/R1, OpenRouter.
- **Database**: PostgreSQL with connection pooling (`pool_size=10`, `max_overflow=20`).
- **Master Flutter Spec**: [`docs/Lashara_Flutter_V1_Master_Development_Specification.md`](docs/Lashara_Flutter_V1_Master_Development_Specification.md).

---

## 💎 Guest Experience & Monetization Engine

Lashara implements a low-friction **Guest-First Onboarding** strategy designed for maximum user acquisition and registration conversion:

1. **Guest Session Creation (`POST /api/v1/guest/session`)**: Returns a secure raw token (`gst_<uuid>_<random>`) while storing a SHA-256 hash in PostgreSQL.
2. **1-Click Featured Waifu Trial Chat (`POST /api/v1/guest/chat`)**: Allows anonymous guests to chat with the active **Featured Waifu** for 1 free trial reply.
3. **Registration Conversion Gate (HTTP 402)**: When the trial reply limit is reached, returns `HTTP 402 Payment Required` with registration required payload.
4. **Guest Conversion Attribution (`POST /api/v1/auth/register`)**: Automatically links `signup_guest_session_id`, sets `converted_user_id` & `converted_at`, and records conversion events.
5. **AdMob Interstitial Policy (`GET /api/v1/config/monetization/ad-eligibility`)**: Tracks user message frequency against remote config. **VIP/Premium users & Superusers are 100% excluded from ads**.

---

## 📱 Flutter Mobile Integration & API Contract Reference

Base API URL: `http://<server-ip>:8000/api/v1`

### 1. Remote Config & Ad Eligibility (`GET /api/v1/config/monetization/ad-eligibility`)
Exposes safe AdMob unit IDs and VIP status for mobile apps:
```json
{
  "admob_enabled": true,
  "banner_unit_id": "ca-app-pub-3940256099942544/6300978111",
  "interstitial_unit_id": "ca-app-pub-3940256099942544/1033173712",
  "rewarded_unit_id": "ca-app-pub-3940256099942544/5224354917",
  "interstitial_frequency": 10,
  "user_is_vip": false
}
```

---

### 2. Character Access Rules Policy (`GET /api/v1/characters`)
Returns waifu characters with backend-evaluated access codes:
- `GUEST_ALLOWED`: Unlocked for guest trial.
- `LOGIN_REQUIRED`: Requires free registration.
- `VIP_REQUIRED`: Requires VIP/Premium subscription.

---

### 3. Authentication & User Profile Endpoints
- `POST /api/v1/auth/register`: Register user with optional `guest_token` for attribution.
- `POST /api/v1/auth/login`: Authenticate and return `{ "access_token": "...", "refresh_token": "...", "token_type": "bearer" }`.
- `POST /api/v1/auth/google`: Authenticate via Google OAuth ID token (`{ "id_token": "..." }`).
- `POST /api/v1/auth/request-otp`: Request 6-digit OTP code for email verification or password reset.
- `POST /api/v1/auth/verify-otp`: Verify 6-digit OTP code.
- `POST /api/v1/auth/reset-password`: Reset password using OTP token.
- `POST /api/v1/auth/refresh`: Rotate refresh token (`{ "refresh_token": "..." }`).
- `GET /api/v1/me`: Fetch authenticated user profile (`UserResponse`).
- `DELETE /api/v1/me`: Permanently delete account & associated data (Google Play Policy Compliant).

---

### 4. Persistent Chat Rooms & SSE Streaming
- `POST /api/v1/conversations`: Get or create 1:1 persistent chat room (`{ "character_id": "..." }`).
- `GET /api/v1/conversations/{id}/messages`: Fetch full chat message history.
- `POST /api/v1/conversations/{id}/messages/stream`: Stream AI companion response via Server-Sent Events (SSE) / WebSocket.

---

## 🛡️ Production Hardened Security & Safeguards

1. **Secret Vault Protection**: Server-side masking (`••••••••••••`) prevents key leakage. Unauthenticated `/api/v1/config` strictly filters secrets.
2. **System Safety Preamble**: Non-overridable `SYSTEM_SAFETY_PREAMBLE` prepended to all AI prompts prohibiting harmful content.
3. **AI Emergency Kill Switch**: `ai_generation_enabled` boolean halts AI generation instantly with HTTP `503 Service Unavailable`.
4. **Client Message Idempotency**: Indexed `idempotency_key` prevents duplicate message generations.
5. **IP Intrusion Defense**: `IPGuardMiddleware` validates direct proxy peer (`TRUSTED_PROXIES`) and blocks banned IPs (`403 Forbidden`).
6. **Admin Audit Logs**: PostgreSQL `audit_logs` records all administrative operations.
7. **Automated Backup Verification**: `scripts/verify_backup.py` tests dump, temporary DB creation, restore, table check, and cleanup.

---

## 🧪 Verification & Test Suite

### 1. Pytest Backend Test Suite (53 Passed)
```powershell
cd backend
.venv\Scripts\python.exe -m pytest
```
```text
================= 53 passed in 33.54s =================
```

### 2. Automated PostgreSQL Backup Verification Gate (PASS)
```powershell
cd backend
.venv\Scripts\python.exe scripts/verify_backup.py
```
```text
BACKUP VERIFICATION: PASS
```

### 3. Next.js Production Build (11 Static Pages)
```powershell
cd admin
npx.cmd next build
```
```text
 ✓ Compiled successfully
   Generating static pages (11/11)
```

---

## 🚀 How to Run Locally

### 1. Start FastAPI Backend Server
```powershell
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- Interactive API Docs: `http://localhost:8000/docs`

### 2. Start Next.js Admin Dashboard
```powershell
cd admin
npm run dev
```
- Admin Console UI: `http://localhost:3000`

---

## 🌐 Production DevOps & Deployment Guide

For step-by-step instructions on deploying the FastAPI Backend and Next.js Admin Console to production servers (Docker Compose, Ubuntu 24.04 VPS, NGINX Reverse Proxy, Certbot SSL, Systemd services, and Firewall rules), see the master deployment guide:

👉 **[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)**

---

## 👤 Superuser Credentials

- **Superuser Email**: `FIRST_SUPERUSER_EMAIL` (configured in `backend/.env`)
- **Superuser Password**: `FIRST_SUPERUSER_PASSWORD` (configured in `backend/.env`)
