# ADR-005: RevenueCat Server-Authoritative Entitlement & Safe Reconciliation

## Status
Accepted (V1.0)

## Context
Client apps (iOS/Android) communicate with Apple App Store and Google Play Store via the RevenueCat SDK. However, trusting client-side claims or expiration timestamps to grant VIP access allows trivial spoofing, replay attacks, and entitlement forgery.

## Decision
1. **Authoritative Ledger**: The FastAPI PostgreSQL database (`users.is_premium`, `users.premium_until`, `payment_transactions`) is the sole authoritative source of VIP access.
2. **Authenticated Webhook**: RevenueCat webhooks are cryptographically validated against `REVENUECAT_WEBHOOK_SECRET`.
3. **SKU Whitelisting**: Only pre-approved product IDs can grant VIP entitlement.
4. **Safe Reconciliation**: The `/api/v1/payments/sync` endpoint queries existing server-verified `PaymentTransaction` records created by webhooks and never manufactures unverified VIP status.
5. **Lifecycle Handling**:
   - `INITIAL_PURCHASE` / `RENEWAL` / `UNCANCELLATION`: Upgrades user.
   - `CANCELLATION`: Preserves VIP until `premium_until` timestamp expires.
   - `EXPIRATION` / `REFUND` / `BILLING_ISSUE`: Revokes VIP immediately.

## Consequences
- Impossible for client to spoof VIP status.
- Consistent cross-platform subscription state.
