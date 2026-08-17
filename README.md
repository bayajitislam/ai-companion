# Luma — AI Companion Platform (Backend & Admin Console)

An enterprise-grade, high-performance **AI Companion Platform** powered by **FastAPI**, **PostgreSQL**, **Google Gemini 2.5 Flash**, **Multi-Provider AI Gateway**, **IP Intrusion Defense System**, and a modern **Next.js 15 SaaS Operator Admin Dashboard**. 

This document serves as the master **API Contract & Integration Reference** for initializing the **Flutter V1 Mobile Application** and conducting future updates.

---

## 🏗️ Architecture & Technology Stack

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        AI COMPANION PLATFORM                           │
├────────────────────────────────────────────────────────────────────────┤
│ 1. Flutter Mobile Client:   iOS & Android (Dart, Provider/Riverpod)    │
│ 2. FastAPI Backend:         Async Python 3.14, SQLAlchemy, Alembic     │
│ 3. PostgreSQL Database:     Persistent Chat Rooms, Memory, Vault       │
│ 4. Unified AI Gateway:      Gemini 2.5, OpenAI GPT-4o, DeepSeek V3/R1  │
│ 5. IP Defense System:       FastAPI Middleware, Banned IP Table        │
│ 6. Next.js Admin Console:   React 19, Tailwind CSS, SaaS Operator UI   │
└────────────────────────────────────────────────────────────────────────┘
```

- **Backend**: FastAPI (Python 3.14), SQLAlchemy 2.0 Async, Alembic Migrations, Pytest, SlowAPI.
- **Admin Dashboard**: Next.js 15 (App Router), React 19, Tailwind CSS, Lucide Icons.
- **AI Gateway**: Google Gemini 2.5 Flash/Pro, OpenAI GPT-4o/mini, DeepSeek V3/R1, OpenRouter / Kimi.
- **Database**: PostgreSQL with connection pooling (`pool_size=10`, `max_overflow=20`).
- **Design Tokens**: Master design specification at [`docs/design-system.md`](docs/design-system.md).

---

## 📱 Flutter Mobile Integration & API Contract Reference

Base API URL: `http://<server-ip>:8000/api/v1`

### 1. Remote Config & App Update Check (`GET /api/v1/config`)
FastAPI serves public configuration tokens on app launch without exposing backend secrets:
```json
{
  "id": 1,
  "admob_enabled": true,
  "ad_banner_unit_id": "ca-app-pub-3940256099942544/6300978111",
  "ad_interstitial_unit_id": "ca-app-pub-3940256099942544/1033173712",
  "ad_rewarded_unit_id": "ca-app-pub-3940256099942544/5224354917",
  "max_daily_free_messages": 50,
  "maintenance_mode": false,
  "ai_generation_enabled": true,
  "min_supported_version": "1.0.0",
  "latest_version": "1.2.0",
  "force_update_message": "A critical update is required to continue using Luma.",
  "play_store_url": "https://play.google.com/store/apps/details?id=com.luma.ai",
  "free_user_provider": "gemini",
  "free_user_model": "gemini-2.5-flash",
  "vip_user_provider": "gemini",
  "vip_user_model": "gemini-2.5-flash"
}
```

#### Flutter Update Check Logic:
- **Hard Update (Force)**: If local `app_version < min_supported_version`, block UI with non-dismissible modal directing to `play_store_url`.
- **Soft Update (Optional)**: If `min_supported_version <= app_version < latest_version`, show optional update dialog with *"Update"* and *"Later"* buttons.

---

### 2. Authentication & User Profile Endpoints
- `POST /api/v1/auth/register`: Register user with email & password.
- `POST /api/v1/auth/login`: Authenticate and return `{ "access_token": "...", "refresh_token": "...", "token_type": "bearer" }`.
- `POST /api/v1/auth/google`: Authenticate via Google 1-Tap OAuth ID token (`{ "id_token": "..." }`).
- `POST /api/v1/auth/request-otp`: Request 6-digit OTP code for email verification or password reset.
- `POST /api/v1/auth/verify-otp`: Verify 6-digit OTP code.
- `POST /api/v1/auth/reset-password`: Reset password using OTP token.
- `POST /api/v1/auth/refresh`: Rotate refresh token (`{ "refresh_token": "..." }`).
- `GET /api/v1/me`: Fetch authenticated user profile (`UserResponse`).
- `DELETE /api/v1/me`: Permanently delete account & associated data (Google Play Policy Compliant).

---

### 3. Character Discovery & Creation
- `GET /api/v1/characters`: Fetch characters (returns public defaults and user's private characters).
- `POST /api/v1/characters`: Create a custom private companion (`{ "name", "title", "system_prompt", "greeting", "avatar_url", "category" }`).

---

### 4. Persistent Chat Rooms & SSE Streaming
- `POST /api/v1/conversations`: Get or create 1:1 persistent chat room (`{ "character_id": "..." }`).
- `GET /api/v1/conversations/{id}/messages`: Fetch full chat message history.
- `POST /api/v1/conversations/{id}/messages/stream`: Stream AI companion response via Server-Sent Events (SSE).
  ```json
  {
    "content": "Hello, how are you?",
    "idempotency_key": "3a7b8c9d-1234-5678-9abc-def012345678"
  }
  ```
  - **Mobile Retry Protection**: `idempotency_key` prevents duplicate AI generations when Flutter retries requests over weak connections.

---

### 5. Avatar File Uploads
- `POST /api/v1/uploads/avatar`: Stream image file (`multipart/form-data`) to Cloudinary CDN or local static storage fallback. Returns `{ "avatar_url": "..." }`.

---

### 6. Content Moderation & Reporting
- `POST /api/v1/reports`: Submit content safety report (`{ "reason": "...", "details": "...", "message_id": "..." }`).

---

## 🛡️ Production Hardened Security & Safeguards

1. **Secret Vault Protection**: Server-side masking (`••••••••••••`) prevents key leakage. Unauthenticated `/api/v1/config` strictly filters secrets using `PublicAppConfigResponse`.
2. **System Safety Preamble**: Non-overridable `SYSTEM_SAFETY_PREAMBLE` prepended to all AI prompts prohibiting harmful content.
3. **AI Emergency Kill Switch**: `ai_generation_enabled` boolean halts AI generation instantly with HTTP `503 Service Unavailable`.
4. **Client Message Idempotency**: Indexed `idempotency_key` prevents duplicate message generations.
5. **IP Intrusion Defense**: `IPGuardMiddleware` validates direct proxy peer (`TRUSTED_PROXIES`) and blocks banned IPs (`403 Forbidden`).
6. **Admin Audit Logs**: PostgreSQL `audit_logs` records all administrative operations.
7. **Automated Backup Verification**: `scripts/verify_backup.py` tests dump, temporary DB creation, restore, table check, and cleanup.

---

## 🧪 Verification & Test Suite

### 1. Pytest Backend Test Suite (34 Passed)
```powershell
cd backend
.venv\Scripts\python.exe -m pytest
```
```text
================ 34 passed, 8 warnings in 5.02s ================
```

### 2. Automated PostgreSQL Backup Verification Gate (PASS)
```powershell
cd backend
.venv\Scripts\python.exe scripts/verify_backup.py
```
```text
Creating backup............... PASS
Creating test database........ PASS
Restoring backup.............. PASS
Checking tables............... PASS
Checking migrations........... PASS
Checking row counts........... PASS
Cleanup....................... PASS

--------------------------------------------------
BACKUP VERIFICATION: PASS
--------------------------------------------------
```

### 3. Next.js Production Build (11 Static Pages)
```powershell
cd admin
npm.cmd run build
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
