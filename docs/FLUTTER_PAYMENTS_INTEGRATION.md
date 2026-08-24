# Flutter & FastAPI Payment Connection Protocol

This document defines the direct network endpoints, request payloads, and connection protocols required to connect the Flutter mobile app with the FastAPI payment system using RevenueCat.

---

## 1. Connection Protocol Overview

```text
1. Login / Register  ──> Receive user.id & Bearer JWT Token
2. Init RevenueCat   ──> RevenueCatService.logIn(user.id)
3. Purchase IAP      ──> Purchases.purchasePackage(package)
4. Webhook Delivery  ──> RevenueCat sends authenticated webhook to FastAPI
5. Check Status      ──> GET /api/v1/payments/subscription-status
6. Safe Reconcile    ──> POST /api/v1/payments/sync (queries server-verified transaction)
```

---

## 2. Mandatory Setup Steps for Flutter

### Step A: Initialize RevenueCat with User ID
Pass the authenticated FastAPI User ID as `appUserID` when configuring RevenueCat:
- **Identifier**: `user.id` (UUID string returned from `/api/v1/auth/login` or `/api/v1/me`).
- When logging out, call `RevenueCatService.logOut()` to prevent user session leakage.

### Step B: Check Subscription Status
Flutter checks VIP entitlement via `GET /api/v1/payments/subscription-status` or `/api/v1/auth/me`.

---

## 3. FastAPI Endpoint Specifications

### 1. Subscription Status Endpoint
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

### 2. Direct Purchase Safe Reconciliation Endpoint
Called by client app upon purchase completion to query server-verified transaction.

- **Endpoint**: `POST /api/v1/payments/sync`
- **Headers**:
  ```http
  Authorization: Bearer <user_access_token>
  Content-Type: application/json
  ```
- **Request Body**:
  ```json
  {
    "product_id": "vip_monthly",
    "transaction_id": "verified_store_transaction_id"
  }
  ```
- **Success Response (`HTTP 200 OK`)**:
  ```json
  {
    "is_premium": true,
    "role_tier": "premium",
    "premium_until": "2026-09-22T16:00:00Z",
    "active_product_id": "vip_monthly",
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

### 3. Server-to-Server Webhook Endpoint (RevenueCat Server Only)
Authoritative processor for real-time purchase, renewal, cancellation, expiration, refund, and billing events.

- **Endpoint**: `POST /api/v1/payments/revenuecat/webhook`
- **Headers**:
  ```http
  Authorization: Bearer <REVENUECAT_WEBHOOK_SECRET>
  Content-Type: application/json
  ```
- **Supported Event Types**:
  - `INITIAL_PURCHASE` / `RENEWAL` / `UNCANCELLATION` $\rightarrow$ Grant VIP Premium
  - `CANCELLATION` $\rightarrow$ Mark Canceled, retain VIP access until `premium_until` expires
  - `EXPIRATION` / `REFUND` / `BILLING_ISSUE` $\rightarrow$ Revoke VIP Premium immediately
