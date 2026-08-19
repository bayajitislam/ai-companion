# Project Evolution — History of Additions Beyond Initial V1 Plan

---

## 1. Summary of Changes

Lashara evolved beyond the initial base specification to incorporate high-value operational, security, and onboarding improvements.

---

## 2. Key Evolutionary Additions (Verified in Codebase)

1. **Guest Session Funnel System**:
   - Initial plan required user registration before any interaction.
   - Evolution: Introduced `guest_sessions` table and `X-Guest-Token` header for instant 1-click trial chat with registration conversion attribution (`signup_guest_session_id`).

2. **Multi-Provider AI Gateway & Remote Kill-Switch**:
   - Initial plan relied solely on a single AI provider model.
   - Evolution: Implemented dynamic failover between Google Gemini and OpenAI, controlled via `AppConfig` and remote `ai_kill_switch_enabled`.

3. **IP Defense & Security Guard**:
   - Added `IPGuardMiddleware` and `banned_ips` table to dynamically block malicious client IPs without app redeployment.

4. **Audit Logging & System Telemetry**:
   - Added `audit_logs` and `system_error_logs` tables and Admin UI viewers (`admin/src/app/logs/page.tsx`) for security oversight.

5. **Admin Telemetry Enhancements**:
   - Added real-time health ping latency badge (`⚡ XX ms`), auto-refresh interval selector (`Off / 30s / 60s`), and CSV exports for billing and user account tables.
