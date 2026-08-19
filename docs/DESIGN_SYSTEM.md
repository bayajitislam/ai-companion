# Lashara — Design System Specification

---

## 1. Theme Philosophy & Aesthetic Token Rules

Lashara uses a **Dark Glassmorphic Anime Aesthetic System**.

### Primary Token Palette

- **Background Base**: `#09090B` (Scaffold / Page Background)
- **Surface Layer**: `#13141F` (Card Surface)
- **Border Overlay**: `#27272A` (1px Solid Border)
- **Cyber Cyan (Primary Accent)**: `#00E5FF` (Buttons, Active Icons, Highlights)
- **Purple Violet (Secondary Accent)**: `#8B5CF6` (Gradients, Hero Banners)
- **VIP Gold (Premium Accent)**: `#F59E0B` (VIP Badges & Tier Indicators)
- **Romance Rose (Accent)**: `#F43F5E` (Favorite Badges & Highlights)
- **Error Red**: `#EF4444` (Alerts & Error Toasts)
- **Success Green**: `#10B981` (Online Badges & Status)

---

## 2. Platform Implementation

- **Next.js Admin Console (`admin/`)**: Vanilla CSS + TailwindCSS utility tokens configured in [`admin/src/app/globals.css`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/admin/src/app/globals.css).
- **Flutter Mobile App (`mobile/`)**: Defined in [`lib/app/theme/app_colors.dart`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/mobile/lib/app/theme/app_colors.dart) and [`lib/app/theme/app_theme.dart`](file:///C:/Users/realb/OneDrive/Documents/ai-companion/mobile/lib/app/theme/app_theme.dart).
