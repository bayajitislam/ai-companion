# Luma — Backend & Admin V1 Final Production Gate

> STATUS: FINAL HARDENING PHASE
>
> PURPOSE: Bring the existing FastAPI backend and Next.js Admin Console
> to production-ready V1 quality before Flutter development begins.

---

# 0. GOLDEN RULE

This document is a HARDENING checklist.

DO NOT redesign the architecture.

DO NOT introduce microservices.

DO NOT introduce Kubernetes.

DO NOT introduce a vector database.

DO NOT add unnecessary infrastructure.

DO NOT add V2 monetization features.

DO NOT add unnecessary AI providers.

DO NOT rewrite working code without a measurable reason.

The current architecture remains:

Flutter
    ↓
FastAPI
    ↓
PostgreSQL
    ↓
AI Gateway
    ↓
Gemini

Next.js Admin
    ↓
FastAPI
    ↓
PostgreSQL

---

# 1. FINAL V1 DEFINITION

Backend V1 must provide:

- Authentication
- Google authentication
- Email authentication
- OTP verification
- Password reset
- JWT access/refresh authentication
- Account deletion
- User isolation
- Character management
- Conversations
- Streaming AI chat
- Message idempotency
- Long-term conversation memory
- AI cost tracking
- AI rate limiting
- AI emergency kill switch
- AI safety controls
- Avatar upload
- User reporting
- Admin management
- Admin audit logs
- IP abuse protection
- System health monitoring
- Production configuration

Admin V1 must provide:

- Dashboard
- User management
- Character management
- Reports/moderation
- AI controls
- AI cost visibility
- System health
- Configuration management
- Audit logs
- IP defense
- Emergency controls

---

# 2. 🔴 SECURITY FINAL AUDIT

## 2.1 Repository Secret Audit

Search the entire repository for:

- API keys
- passwords
- JWT secrets
- database URLs
- SMTP credentials
- Cloudinary secrets
- Google OAuth secrets
- admin credentials

Check:

- source files
- README files
- tests
- fixtures
- logs
- examples
- git history

No real credentials may exist in source control.

---

## 2.2 Environment Variables

Required pattern:

.env
.env.example

`.env` must never be committed.

`.env.example` contains placeholders only.

Example:

DATABASE_URL=postgresql://...
JWT_SECRET=CHANGE_ME
GEMINI_API_KEY=CHANGE_ME

Never place production credentials in `.env.example`.

---

# 3. 🔴 SUPERUSER SECURITY

The previously exposed development credential must be considered compromised.

Actions:

1. Change the password.
2. Check repository history.
3. Remove any exposed credential from documentation.
4. Rotate related credentials if necessary.
5. Verify production uses environment-based credentials.

Never display actual admin credentials in README.

---

# 4. 🔴 SECRET VAULT SECURITY

Admin configuration may contain:

- AI API keys
- SMTP credentials
- Cloudinary credentials
- OAuth credentials
- Ad configuration
- other sensitive values

Rules:

1. Secrets must be encrypted at rest.
2. Secrets must never be returned to the browser.
3. Secrets must never appear in logs.
4. Secrets must never appear in audit logs.
5. Secrets must never appear in exceptions.
6. Only authorized administrators can modify secrets.
7. Browser UI displays masked values.

Example:

Good:

••••••••••••••

Bad:

AIzaSyXXXXXXXXXXXX

---

# 5. 🔴 AUTHENTICATION TESTING

Verify:

- registration
- email verification
- login
- Google login
- OTP request
- OTP expiration
- OTP reuse prevention
- password reset
- logout
- refresh token
- refresh token rotation
- token expiration
- revoked refresh token
- account deletion

Expected behavior must be documented and tested.

---

# 6. 🔴 AUTHORIZATION & USER ISOLATION

Every protected resource must verify ownership.

Test:

User A
    ↓
Cannot access
    ↓
User B conversation
User B messages
User B characters
User B memory
User B uploads
User B reports
User B account data

Never rely on:

- Flutter hiding UI
- Admin UI hiding buttons
- frontend route protection

Authorization must happen in FastAPI.

---

# 7. 🔴 ADMIN AUTHORIZATION

Every admin endpoint must verify:

Authenticated
    ↓
Admin role
    ↓
Permission
    ↓
Action

Never rely only on Next.js UI restrictions.

A normal user must receive:

403 Forbidden

when attempting admin-only operations.

---

# 8. 🔴 ADMIN ROLE FOUNDATION

Even if V1 has only one administrator, structure the backend so roles can exist.

Minimum:

SUPER_ADMIN

Future:

ADMIN
MODERATOR
SUPPORT
ANALYST

Do not implement complex RBAC unless required.

The architecture only needs to be ready for it.

---

# 9. 🔴 IP DEFENSE

IP protection must NOT blindly trust:

X-Forwarded-For

Correct architecture:

Internet
    ↓
Trusted Reverse Proxy
    ↓
FastAPI
    ↓
Trusted client IP extraction
    ↓
IPGuardMiddleware

Configure trusted proxies explicitly.

Never allow arbitrary clients to spoof their IP through headers.

---

# 10. 🔴 IP BAN STRATEGY

IP banning is an additional defense layer.

Do not treat IP as a permanent user identity.

Primary abuse controls:

User/account rate limits
+
Endpoint rate limits
+
AI usage limits
+
IP rate limits
+
IP blocking when necessary

Avoid aggressive permanent IP bans because mobile networks and NAT can share public IP addresses.

---

# 11. 🔴 RATE LIMITING

Rate limit at minimum:

Authentication
OTP
Password reset
Chat generation
Character creation
Avatar upload
Report creation
Admin login

AI generation requires per-user limits.

Example:

Free user
    ↓
Daily message allowance
    ↓
Limit reached
    ↓
No AI generation

All limits should return consistent API errors.

---

# 12. 🔴 AI EMERGENCY CONTROLS

Admin must be able to disable AI generation immediately.

Required:

AI Generation
[ ON ]

When disabled:

All AI generation requests fail safely.

No Gemini request should be made.

The setting must be checked server-side.

The client cannot bypass it.

---

# 13. 🔴 AI COST PROTECTION

Implement and verify:

- per-user limits
- daily limits
- request limits
- maximum input size
- maximum output tokens
- global emergency switch
- model restrictions
- cost tracking

Never allow a client to freely select an expensive model.

Model selection is controlled by backend policy.

---

# 14. 🔴 IDEMPOTENCY

Chat generation must support:

idempotency_key

Flow:

Client
    ↓
Request
    ↓
idempotency_key
    ↓
Backend
    ↓
Existing result?
   ├── YES → return existing result
   └── NO → generate

Tests:

- same key twice
- same key after timeout
- same key during streaming
- concurrent duplicate requests

No duplicate AI generation should occur.

---

# 15. 🔴 AI SAFETY ARCHITECTURE

Never rely only on the system prompt.

Required conceptual pipeline:

User input
    ↓
Input validation
    ↓
Platform safety policy
    ↓
Character instructions
    ↓
AI provider
    ↓
Output validation/safety handling
    ↓
User

Platform safety rules must have higher priority than user-created character instructions.

Character prompts must not be allowed to override platform safety rules.

---

# 16. 🔴 CONTENT REPORTING

Required endpoint:

POST /api/v1/reports

A user should be able to report:

- character
- message
- conversation/content

Admin must be able to:

- view report
- filter reports
- inspect relevant context
- mark resolved
- dismiss
- take moderation action

Sensitive moderation data must be protected.

---

# 17. 🔴 CHARACTER PROMPT SECURITY

Character fields:

- name
- description
- personality
- system prompt

must be validated.

Do not blindly trust character-created instructions.

Final AI instruction hierarchy must remain controlled by the platform.

---

# 18. 🔴 CHAT STREAMING

V1 preferred path:

POST /messages/stream
    ↓
SSE
    ↓
Flutter

Verify:

- normal stream
- timeout
- provider error
- client disconnect
- partial response
- cancellation
- duplicate request
- invalid message
- oversized message

The database must remain consistent if streaming fails.

---

# 19. 🟠 SSE VS WEBSOCKET

Current project contains:

SSE
+
WebSocket

For V1:

Prefer SSE for AI response streaming.

Do not maintain two production chat streaming paths unless WebSocket has a real V1 requirement.

If WebSocket is retained:

- document why
- test it
- secure it
- avoid allowing it to become a second inconsistent chat implementation

---

# 20. 🟠 MEMORY SYSTEM

Current approach:

Every N messages
    ↓
summary
    ↓
conversation.summary

Keep this for V1.

Do not build vector memory yet.

Verify:

- summary generation failure does not break chat
- summary does not overwrite recent messages
- summaries are transactional
- summary jobs cannot run indefinitely
- duplicate summarization is prevented
- conversation remains usable if summarization fails

Use product wording:

"Long-term conversational memory"

Do NOT claim:

"Infinite memory"

---

# 21. 🟠 DATABASE INTEGRITY

Review all models for:

- primary keys
- foreign keys
- unique constraints
- indexes
- nullable fields
- timestamps
- cascade behavior
- transaction boundaries

All schema changes must use:

Alembic

Never manually modify production schema.

---

# 22. 🟠 DATABASE INDEX REVIEW

Verify indexes exist for frequent queries.

At minimum review:

users
characters
conversations
messages
reports
audit_logs
banned_ips

Index based on actual query patterns.

Do not blindly index every column.

---

# 23. 🟠 DATABASE MIGRATION TEST

Test:

Fresh PostgreSQL
    ↓
Alembic upgrade head
    ↓
Application starts
    ↓
Tests pass

Also test:

Previous schema
    ↓
Alembic upgrade head
    ↓
Application starts

---

# 24. 🟠 BACKUP & RESTORE

Production PostgreSQL must have:

- automated backups
- retention policy
- restore procedure

Perform at least one real restoration test.

Definition:

A backup is NOT considered verified
until it has successfully been restored.

---

# 25. 🟠 ACCOUNT DELETION

Google Play users must be able to delete their account.

Verify:

DELETE /api/v1/me

Deletion behavior must be documented.

Determine what happens to:

- profile
- characters
- conversations
- messages
- memories
- uploaded images
- reports
- analytics records

Do not leave unexpected personal data behind.

---

# 26. 🟠 FILE UPLOAD SECURITY

Avatar upload must verify:

- MIME type
- file size
- actual image format
- image dimensions
- filename safety

Do not trust file extensions.

Recommended pipeline:

Upload
 ↓
Validate
 ↓
Process
 ↓
Moderate
 ↓
Cloudinary
 ↓
Store safe URL

---

# 27. 🟠 CLOUDINARY FAILURE

If Cloudinary is unavailable:

- return a clean API error
- do not expose credentials
- do not corrupt user data
- do not leave broken database records

---

# 28. 🟠 API ERROR STANDARDIZATION

Every API error should follow a consistent structure.

Example:

{
  "error": {
    "code": "RATE_LIMITED",
    "message": "Too many requests.",
    "request_id": "..."
  }
}

Never expose:

- Python stack traces
- SQL errors
- API keys
- internal filesystem paths
- infrastructure details

---

# 29. 🟠 REQUEST VALIDATION

Every user-controlled input must have limits.

Examples:

message length
character name
character description
system prompt
avatar size
pagination
search query
OTP
email

Never accept unlimited request bodies.

---

# 30. 🟠 CORS

Production CORS must allow only trusted origins.

Development:

localhost

Production:

official application/backend origins

Never use:

allow_origins=["*"]

with authenticated credentials.

---

# 31. 🟠 HTTPS

Production must use HTTPS.

Never send:

- access tokens
- refresh tokens
- passwords
- API secrets

over plain HTTP.

---

# 32. 🟠 LOGGING

Production logs must help diagnose:

- API failures
- AI failures
- authentication problems
- database problems
- performance problems

Never log:

- passwords
- access tokens
- refresh tokens
- API keys
- full private conversations
- OTP values

Use request IDs where practical.

---

# 33. 🟠 HEALTH CHECKS

Provide separate health concepts.

Example:

GET /health

Basic application health.

GET /health/ready

Checks whether required dependencies are ready.

Admin dashboard should display:

API
Database
AI Provider
Email
Storage

with:

Healthy
Degraded
Unavailable

---

# 34. 🟠 OBSERVABILITY

Before Flutter integration, make sure you can answer:

- How many requests are failing?
- Is Gemini failing?
- What is average AI latency?
- What is AI cost today?
- What endpoint is slow?
- Are users hitting rate limits?
- Is database connectivity healthy?

Do not build a massive observability platform.

Simple reliable metrics are enough for V1.

---

# 35. 🟠 ADMIN DASHBOARD — OVERVIEW

Dashboard should answer:

How is Luma doing?

Minimum KPIs:

Users
Active users
Messages
AI requests
AI cost
Reports
System health

Avoid unnecessary charts.

---

# 36. 🟠 ADMIN — USER MANAGEMENT

Required:

Search
Filter
Pagination
View user
Ban
Unban
Grant VIP if enabled
Revoke VIP
Delete account

User detail should show:

Profile
Status
Plan
Usage
Characters
Reports
Account actions

Do not expose private data unnecessarily.

---

# 37. 🟠 ADMIN — CHARACTER MANAGEMENT

Required:

List
Search
Filter
Create
Edit
Disable
Delete

Character data:

Name
Description
Category
Avatar
Prompt
Status

Character prompt should never be shown to unauthorized roles.

---

# 38. 🟠 ADMIN — REPORTS

Required:

Pending
Resolved
Dismissed

Actions:

Review
Resolve
Dismiss
Ban user
Disable character

Every moderation action must be audited.

---

# 39. 🟠 ADMIN — AI CONTROL

Admin must show:

Current provider
Current free model
Current premium model
AI status
AI kill switch
Usage
Token counts
Cost
Error rate
Latency

V1 runtime should preferably use:

Gemini

The multi-provider abstraction may remain,
but do not add unnecessary provider complexity.

---

# 40. 🟠 ADMIN — AI COST

Show:

Today
This week
This month

And:

Input tokens
Output tokens
Total tokens
Estimated cost

Useful breakdown:

Model
Requests
Tokens
Cost

Cost information must be treated as an estimate unless
provider billing data is directly available.

---

# 41. 🟠 ADMIN — SYSTEM CONFIGURATION

Configuration categories:

AI
Email
Storage
Authentication
Ads

Sensitive values must be masked.

Changes must be audited.

---

# 42. 🟠 ADMIN — EMERGENCY CONTROLS

Minimum:

AI Generation ON/OFF
Registration ON/OFF
Character Creation ON/OFF
Maintenance Mode ON/OFF

Every emergency action requires:

Confirmation
Audit log
Server-side enforcement

---

# 43. 🟠 ADMIN — AUDIT LOG

Track:

Admin
Action
Target
Timestamp
Result

Examples:

User banned
User unbanned
VIP granted
Character disabled
AI disabled
Configuration changed
IP blocked

Never store secrets.

---

# 44. 🟠 ADMIN — IP DEFENSE

Admin should provide:

Blocked IPs
Search
Add block
Remove block
Reason
Timestamp

Avoid displaying unnecessary personal information.

---

# 45. 🟠 ADMIN — SYSTEM STATUS

Show:

FastAPI
PostgreSQL
AI
Email
Storage

Use semantic status:

Healthy
Warning
Unavailable

Do not depend only on color.

---

# 46. 🟡 ADMIN UX RULES

Follow:

admin/AGENTS.md

Core principles:

- operator first
- information hierarchy
- clear actions
- reusable components
- consistent spacing
- consistent typography
- consistent colors
- consistent radius
- loading states
- empty states
- error states
- success feedback
- destructive confirmation
- keyboard accessibility
- dark/light parity

Admin is an operational control center.

It is NOT a marketing website.

---

# 47. 🟡 ADMIN DESIGN SYSTEM

Single source of truth:

docs/design-system.md

Do not create page-specific colors.

Do not create page-specific spacing.

Do not create duplicate components.

If a component is needed in multiple places:

create/reuse a shared component.

---

# 48. 🟡 ADMIN PERFORMANCE

Verify:

- production build succeeds
- no unnecessary client components
- pagination for large datasets
- no huge API payloads
- images optimized
- tables don't load thousands of rows
- unnecessary requests avoided

Do not optimize prematurely.

Measure before making complex changes.

---

# 49. 🟡 FRONTEND SECURITY

Next.js must never contain:

- database credentials
- Gemini secret
- SMTP secret
- Cloudinary secret
- JWT signing secret

Browser only receives data required for the current operation.

---

# 50. 🟡 BACKEND API DOCUMENTATION

Every production API should have:

- clear endpoint name
- request schema
- response schema
- authentication requirement
- error behavior

Use Pydantic schemas.

Do not expose internal database models directly as API contracts.

---

# 51. 🟡 PYDANTIC RULE

Use dedicated request/response schemas.

Do not return SQLAlchemy ORM models directly as uncontrolled API responses.

Example:

UserDB
    ↓
UserResponse

This prevents accidental exposure of:

password hashes
internal flags
private metadata
sensitive fields

---

# 52. 🟡 SQLALCHEMY RULE

Use:

SQLAlchemy 2.x async

Keep database access inside appropriate service/repository boundaries.

Avoid database queries scattered randomly throughout route handlers.

---

# 53. 🟡 ALEMBIC RULE

All schema changes:

Model
 ↓
Alembic migration
 ↓
Migration test
 ↓
Deploy

Never edit production schema manually.

---

# 54. 🟡 PASSWORD SECURITY

Use:

Argon2id

Never:

MD5
SHA1
plain SHA256
plain text passwords

Never return password hashes to clients.

---

# 55. 🟡 JWT SECURITY

Verify:

- short-lived access token
- refresh token expiration
- rotation
- revocation strategy
- secure storage expectations
- logout behavior

Do not place sensitive information inside JWT payloads unnecessarily.

---

# 56. 🟡 TESTING REQUIREMENT

Current tests:

28 passing

Do NOT chase a specific test count.

Prioritize coverage of important behavior.

Required categories:

Authentication
Authorization
User isolation
AI generation
AI failure
Idempotency
Rate limiting
Safety
Admin permissions
Account deletion
Configuration security
IP defense
Database behavior

---

# 57. 🔴 SECURITY TEST MATRIX

Before declaring ready:

[ ] User A cannot access User B conversation
[ ] User A cannot access User B message
[ ] User A cannot access User B character
[ ] User A cannot access User B memory
[ ] User A cannot access User B upload
[ ] User A cannot access User B report
[ ] Normal user cannot access admin API
[ ] Banned user cannot generate AI
[ ] Expired token rejected
[ ] Revoked refresh token rejected
[ ] Duplicate idempotency request does not generate twice
[ ] AI kill switch prevents provider call
[ ] Rate limit returns 429
[ ] Invalid input rejected
[ ] Secret never appears in API response
[ ] Secret never appears in logs
[ ] Secret never appears in audit logs
[ ] Arbitrary forwarded IP cannot bypass IP defense
[ ] Account deletion removes intended personal data

---

# 58. 🔴 FAILURE TEST MATRIX

Simulate:

[ ] Gemini unavailable
[ ] Gemini timeout
[ ] Gemini rate limit
[ ] PostgreSQL unavailable
[ ] SMTP unavailable
[ ] Cloudinary unavailable
[ ] Client disconnect during stream
[ ] Duplicate chat request
[ ] Expired authentication
[ ] Network interruption
[ ] Invalid upload
[ ] Large upload
[ ] Invalid character prompt
[ ] AI disabled

Every failure must produce a controlled result.

---

# 59. 🔴 PRODUCTION CONFIGURATION

Separate:

development
staging
production

Never:

development → production database

Never use production secrets locally.

Never use development API keys in production.

---

# 60. 🔴 BACKUP VERIFICATION

Before release:

[ ] Backup created
[ ] Backup stored safely
[ ] Restore tested
[ ] Restore documented
[ ] Retention policy defined

---

# 61. 🟠 DEPENDENCY REVIEW

Review backend and admin dependencies.

Check:

- unnecessary packages
- outdated packages
- known vulnerabilities
- unused packages

Do not blindly upgrade everything.

Upgrade intentionally.

Run full tests after dependency updates.

---

# 62. 🟠 CLEANUP

Before Flutter:

Remove or document:

- dead code
- unused endpoints
- unused environment variables
- unused providers
- unused UI pages
- temporary debugging code
- console debug statements
- development-only shortcuts

Do not delete something merely because it isn't currently used
if it is intentionally reserved for V2.

Document intentional future infrastructure.

---

# 63. 🟠 README ACCURACY

README must describe the current implementation.

Do not claim:

"infinite memory"

Use:

"long-term conversational memory"

Do not claim:

"Google Play compliant"

Use:

"designed with Google Play policy requirements in mind"

Do not claim:

"enterprise-grade"

unless the statement is meaningful and defensible.

Prefer factual descriptions.

---

# 64. 🟢 FINAL BUILD CHECK

Backend:

[ ] Application starts
[ ] Migrations succeed
[ ] Tests pass
[ ] No secrets committed
[ ] Production configuration works
[ ] Health endpoints work
[ ] API docs work
[ ] Error handling verified

Admin:

[ ] npm build succeeds
[ ] No TypeScript errors
[ ] No console errors
[ ] Authentication works
[ ] Authorization works
[ ] Dashboard loads
[ ] Tables paginate
[ ] Loading states work
[ ] Empty states work
[ ] Error states work
[ ] Dark theme works
[ ] Light theme works
[ ] Dangerous actions require confirmation

---

# 65. 🟢 FINAL PRODUCTION GATE

Do NOT begin Flutter until every CRITICAL item is complete.

Critical:

[ ] Security audit
[ ] Secret audit
[ ] Authentication
[ ] Authorization
[ ] User isolation
[ ] AI safety
[ ] AI rate limits
[ ] AI kill switch
[ ] Idempotency
[ ] Account deletion
[ ] IP handling
[ ] Database integrity
[ ] Backup/restore
[ ] Production configuration
[ ] Critical tests

Then:

[ ] Backend production build verified
[ ] Admin production build verified
[ ] Staging environment tested
[ ] Full smoke test completed

---

# 66. FINAL SIGN-OFF

Record:

Backend version:
Admin version:
Database migration:
Test count:
Production build:
Date:

Backend:

[ ] APPROVED

Admin:

[ ] APPROVED

Flutter development may begin only after both are approved.

---

# 67. AFTER THIS DOCUMENT

Once this document is completed:

STOP backend feature development.

STOP admin feature development.

Do not start V2.

Next project phase:

Flutter V1.

Flutter will consume the existing FastAPI API.

Do not redesign the backend merely to make Flutter easier.

If Flutter exposes a genuine API problem:

1. document the problem
2. reproduce it
3. fix the smallest appropriate backend layer
4. add a regression test
5. update API documentation

Then continue Flutter development.

---

# 68. AI CODING AGENT EXECUTION RULES

When working on this document:

1. Read the existing implementation first.
2. Never assume a feature is missing.
3. Verify before modifying.
4. Fix one section at a time.
5. Do not rewrite working architecture.
6. Do not introduce unnecessary dependencies.
7. Do not introduce V2 features.
8. Do not introduce new infrastructure without justification.
9. Run relevant tests after each security change.
10. Run the complete test suite before completion.
11. Run the production admin build before completion.
12. Report changed files.
13. Report database migrations.
14. Report API changes.
15. Report security implications.
16. Report remaining risks.
17. Never claim a checklist item is complete without verification.
18. Update documentation when behavior changes.
19. Keep backend and admin contracts synchronized.
20. Prefer the smallest safe change.

---

# 69. SUCCESS CRITERIA

The goal is NOT:

"Zero possible bugs."

The goal is:

A secure, predictable, observable, maintainable V1 backend
and admin console that can safely support the Flutter client.

When this document is complete:

Backend = FROZEN FOR V1

Admin = FROZEN FOR V1

Next step = FLUTTER V1