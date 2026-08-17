# Flutter Engineering Rules

## Stack
- Flutter / Dart
- Riverpod
- Dio
- go_router
- flutter_secure_storage

## Rules
1. Riverpod is the application state-management solution.
2. Dio is the HTTP client.
3. Do not introduce another state-management library without approval.
4. Do not call APIs directly from widgets.
5. Keep business logic outside widgets.
6. Centralize API configuration and error handling.
7. Handle loading, success, empty and error states.
8. Store sensitive credentials securely.
9. Never include Gemini credentials.
10. Keep widgets small and reusable.
11. Centralize navigation with go_router.
12. Test important business logic.
13. Follow Dart/Flutter linting and formatting.
14. Do not implement future-version features during V1.
