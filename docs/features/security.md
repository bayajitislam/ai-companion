# Feature Specification — IP Defense, Rate Limiting & Audit Trail

---

## 1. Security Infrastructure

1. **IP Defense Guard (`IPGuardMiddleware`)**:
   - Inspects client IP address on incoming requests.
   - Banned IPs (stored in `banned_ips` table) receive an immediate `403 Forbidden` with `"IP Address is banned"`.

2. **Rate Limiting (SlowAPI)**:
   - Auth endpoints rate-limited to 5 requests / minute.
   - AI chat endpoints rate-limited to prevent abuse.

3. **Audit Trail (`audit_logs`)**:
   - `AuditLogService` records administrative actions (IP bans, config changes, character toggles) with `user_id`, `action`, `resource`, `ip_address`, and JSON details.

4. **System Error Telemetry (`system_error_logs`)**:
   - Unhandled exceptions and provider API failures are recorded in `system_error_logs` for Admin inspection ([`admin/src/app/logs/page.tsx`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/admin/src/app/logs/page.tsx)).
