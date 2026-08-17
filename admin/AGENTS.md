# Next.js Admin Engineering Rules

## Core Golden Rule
> **Luma Admin should feel boring in the best possible way.**
> - Your Mobile app makes users feel: ✨ *"This feels beautiful and personal."*
> - Your Admin dashboard makes operators feel: 🧠 *"I immediately understand what's happening and I know what to do."*

---

## Stack
- Next.js 15 (App Router)
- TypeScript
- Tailwind CSS
- Shadcn UI primitives

---

## 25 Mandatory Admin UI Rules

1. Admin is an operational control center, not a marketing page.
2. Prioritize information hierarchy and task completion.
3. Reuse shared components.
4. Do not create page-specific versions of existing components.
5. Use consistent spacing, typography, colors, and radius tokens (see `docs/design-system.md`).
6. Every async operation must have:
   - loading state (Skeleton)
   - success state
   - error state
   - empty state where applicable
7. Destructive operations require confirmation dialogs.
8. Sensitive operations require appropriate admin permissions.
9. Never expose secrets in UI or API responses.
10. Never connect the browser directly to PostgreSQL.
11. All business operations go through FastAPI.
12. Never trust client-side permissions.
13. Use tables for large datasets.
14. Use cards for summaries and KPIs.
15. Search/filter/pagination should be used for large datasets.
16. Dark and light themes must both be supported equally.
17. Do not add animations unless they improve usability.
18. Avoid excessive gradients.
19. Avoid excessive rounded cards.
20. Do not introduce a new UI library when an existing component can solve the problem.
21. Do not implement V2 features during V1.
22. Every sensitive admin action should be auditable in `audit_logs`.
23. Prefer clear labels over clever UI.
24. Accessibility and keyboard navigation matter.
25. Before changing the design system, update `docs/design-system.md`.
