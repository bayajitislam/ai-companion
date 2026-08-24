# RevenueCat Webhook & Backend Integration Guide

This guide explains how the FastAPI backend connects with **RevenueCat** to handle In-App Purchases (IAP) across Google Play Store (Android), Apple App Store (iOS), and Stripe (Web).

---

## 1. Overview of Architecture & Trust Model

```text
📱 Flutter App  ───> Purchases.purchase(PurchaseParams) ───> 🛒 RevenueCat Server
       │                                                      │
       │ (Safe Reconciliation Query)                          │ (Authoritative Signed Webhook)
       ▼                                                      ▼
  POST /api/v1/payments/sync                    POST /api/v1/payments/revenuecat/webhook
       │                                                      │
       └──────────────────> 🗄️ FastAPI Backend <──────────────┘
                                  │
                    Authoritative Database Ledger
                 (user.is_premium, payment_transactions)
```

- **Client App**: Initiates purchases via RevenueCat SDK (`purchases_flutter`).
- **RevenueCat Server**: Validates receipts with Apple & Google, then notifies the backend via authenticated webhook.
- **FastAPI Backend**: Authoritative source of entitlement. Reconciles transactions, whitelists SKUs, and updates user VIP status.

---

## 2. Setting Up RevenueCat Dashboard

1. Create an account at [RevenueCat.com](https://www.revenuecat.com/).
2. Create a new **Project** (`Lashara AI Companion`).
3. Add your Apps under **Project Settings**:
   - **App Store (iOS)**: Bundle ID `com.lashara.ai`.
   - **Google Play (Android)**: Package Name `com.lashara.ai`.
4. Configure **Entitlements**:
   - Identifier: `vip_subscription` (Description: VIP Premium Access).
5. Configure **Offerings & Packages**:
   - Package: `$rc_monthly` ➔ Product: `vip_monthly` ($4.99/mo)
   - Package: `$rc_annual`  ➔ Product: `vip_annual` ($49.99/yr)

---

## 3. Configuring Webhook in RevenueCat

1. Navigate to **Integrations** in the RevenueCat Sidebar.
2. Click **Webhooks**.
3. Set **Webhook URL**:
   ```
   https://api.yourdomain.com/api/v1/payments/revenuecat/webhook
   ```
4. Set **Authorization Header**:
   ```
   Bearer <REVENUECAT_WEBHOOK_SECRET>
   ```

---

## 4. Backend Environment Configuration

Add the webhook secret in `backend/.env`:

```env
# RevenueCat Webhook Authorization Secret (Mandatory in Production)
REVENUECAT_WEBHOOK_SECRET=your_production_webhook_secret_here
```

---

## 5. Webhook Events & V1 Business Rules

Your FastAPI backend (`/api/v1/payments/revenuecat/webhook`) processes the following events:

| RevenueCat Event | Backend Action | Resulting VIP State | Rationale |
| :--- | :--- | :--- | :--- |
| `INITIAL_PURCHASE` | Sets `user.is_premium = True` & `user.premium_until` | `ACTIVE` | Validates SKU against whitelist and upgrades user. |
| `RENEWAL` | Extends `user.premium_until` to next billing date | `ACTIVE` | Subscription renewed by app store. |
| `UNCANCELLATION` | Re-enables auto-renew and maintains `user.is_premium = True` | `ACTIVE` | User opted back in before expiration. |
| `CANCELLATION` | Updates status to `CANCELED`, **preserves VIP access until `premium_until` expires** | `ACTIVE` (until expires) | Paid period remains active until end of billing cycle. |
| `EXPIRATION` | Sets `user.is_premium = False` & `user.premium_until = None` | `EXPIRED` | Paid subscription period has ended. |
| `REFUND` | Immediately revokes VIP (`is_premium = False`, `premium_until = None`) | `REFUNDED` | Store refunded the payment. |
| `BILLING_ISSUE` | Immediately revokes VIP (`is_premium = False`) | `EXPIRED` | Payment method failed. Renewal will restore VIP. |

---

## 6. Security & Whitelisting Rules

- **SKU Whitelist**: Only authorized SKUs (`vip_monthly`, `vip_yearly`, `vip_annual`, `vip_subscription`, `$rc_monthly`, `$rc_annual`) can grant VIP status.
- **Idempotent Processing**: Webhook transactions are indexed by `transaction_id` to prevent replay attacks.
- **Cross-Account Protection**: Transactions cannot be claimed or synced across different user IDs.
- **Safe Reconciliation**: `/payments/sync` never grants VIP from client claims alone; it requires a matching server-verified transaction.
