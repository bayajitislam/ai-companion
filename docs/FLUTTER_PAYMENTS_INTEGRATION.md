# Flutter & FastAPI Payment Connection Protocol

This document defines the direct network endpoints, request payloads, and connection protocols required to connect a Flutter app with the FastAPI payment system using RevenueCat.

---

## 1. Connection Protocol Overview

```
1. Login / Register  ──> Receive user.id & Bearer JWT Token
2. Init RevenueCat   ──> Set Purchases.configure(appUserID = user.id)
3. Purchase IAP      ──> Store Purchase via RevenueCat SDK
4. Sync Backend      ──> POST /api/v1/payments/sync
5. Check Status      ──> GET /api/v1/payments/subscription-status
```

---

## 2. Mandatory Setup Steps for Flutter

### Step A: Initialize RevenueCat with User ID
Pass the authenticated FastAPI User ID as `appUserID` when configuring RevenueCat:
- **Identifier**: `user.id` (UUID string returned from `/api/v1/auth/login` or `/api/v1/me`).

### Step B: Call Payment Sync Endpoint Upon Purchase
When an IAP purchase completes in Flutter, notify FastAPI directly via `POST /api/v1/payments/sync`.

---

## 3. FastAPI Endpoint Specifications

### 1. Direct Purchase Sync Endpoint
Instant backend entitlement sync called right after purchase.

- **Endpoint**: `POST /api/v1/payments/sync`
- **Headers**:
  ```http
  Authorization: Bearer <user_access_token>
  Content-Type: application/json
  ```
- **Request Body**:
  ```json
  {
    "product_id": "vip_monthly_subscription",
    "transaction_id": "original_transaction_id_or_receipt"
  }
  ```
- **Success Response (`HTTP 200 OK`)**:
  ```json
  {
    "is_premium": true,
    "role_tier": "premium",
    "premium_until": "2026-09-22T16:00:00Z",
    "active_product_id": "vip_monthly_subscription",
    "status": "ACTIVE"
  }
  ```
- **Error Response (`HTTP 403 Forbidden` for Guest Users)**:
  ```json
  {
    "detail": "Guest accounts must register before subscribing to VIP Premium."
  }
  ```
  *(Header: `X-Error-Code: REGISTRATION_REQUIRED`)*

---

### 2. Subscription Status Endpoint
Query current user VIP status, expiration timestamp, and active product.

- **Endpoint**: `GET /api/v1/payments/subscription-status`
- **Headers**:
  ```http
  Authorization: Bearer <user_access_token>
  ```
- **Success Response (`HTTP 200 OK`)**:
  ```json
  {
    "is_premium": true,
    "role_tier": "premium",
    "premium_until": "2026-09-22T16:00:00Z",
    "active_product_id": "vip_subscription",
    "status": "ACTIVE"
  }
  ```

---

### 3. Server-to-Server Webhook Endpoint (RevenueCat Server Only)
Automatically processes background renewals, expirations, cancellations, and refunds.

- **Endpoint**: `POST /api/v1/payments/revenuecat/webhook`
- **Headers**:
  ```http
  Authorization: Bearer <REVENUECAT_WEBHOOK_SECRET>
  Content-Type: application/json
  ```
- **Supported Event Types**:
  - `INITIAL_PURCHASE` / `RENEWAL` $\rightarrow$ Grant VIP Premium
  - `EXPIRATION` / `CANCELLATION` / `REFUND` $\rightarrow$ Revoke VIP Premium
