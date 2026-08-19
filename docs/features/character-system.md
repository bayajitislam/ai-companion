# Feature Specification — Character System

---

## 1. Character Access Levels

1. **`GUEST_ALLOWED` / `is_featured == True`**:
   - Accessible by unauthenticated guest visitors (e.g. Featured Waifu "Lashara").
2. **`LOGIN_REQUIRED`**:
   - Accessible by registered users (`is_active == True`).
3. **`VIP_REQUIRED`**:
   - Accessible ONLY by premium subscribers (`is_premium == True`).

---

## 2. Character Creation & Customization
- Users can create personal AI characters via `POST /api/v1/characters`.
- Superusers can toggle character visibility (`is_public`), featured status (`is_featured`), and active state (`is_active`) via Admin Panel (`admin/src/app/characters/page.tsx`).
