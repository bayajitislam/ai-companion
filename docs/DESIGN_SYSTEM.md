# Lashara — Design System Specification

> **Aesthetic Philosophy:** Premium Dark Glassmorphism with Radiant Cyber-Anime Accents.  
> **Target Applications:** Flutter Mobile Client (`lashara/`) and Next.js Admin Control Vault (`admin/`).

---

## 1. Color Tokens & Palette

### Flutter Mobile Palette (`AppPalette`)

```dart
class AppPalette {
  // Background & Core Surfaces
  static const Color background        = Color(0xFF090A10); // Deep Obsidian
  static const Color surface           = Color(0xFF131522); // Dark Glass Surface
  static const Color surfaceElevated   = Color(0xFF1C1E30); // Elevated Card Surface
  static const Color surfaceTranslucent= Color(0x99131522); // 60% Alpha Glass

  // Brand Accent Gradients
  static const Color primary           = Color(0xFFFF3366); // Neon Sakura Crimson
  static const Color primaryLight      = Color(0xFFFF6B95); // Bright Coral Pink
  static const Color secondary         = Color(0xFF7928CA); // Royal Cyber Purple
  static const Color accentGold        = Color(0xFFFFB800); // VIP Golden Sparkle
  static const Color accentCyan        = Color(0xFF00E5FF); // Electric Cyan

  // Functional & State Colors
  static const Color success           = Color(0xFF00E676); // Emerald Green
  static const Color warning           = Color(0xFFFFAB00); // Amber Warning
  static const Color error             = Color(0xFFFF5252); // Red Alert
  static const Color info              = Color(0xFF29B6F6); // Info Sky Blue

  // Typography & Text
  static const Color textPrimary       = Color(0xFFFFFFFF); // High Contrast White
  static const Color textSecondary     = Color(0xFF9E9EB8); // Muted Slate Grey
  static const Color textTertiary      = Color(0xFF5A5C75); // Subtle Hint Grey

  // Borders & Glows
  static const Color borderLight       = Color(0x1AFFFFFF); // 10% White Border
  static const Color borderFocus       = Color(0x4DFF3366); // 30% Neon Primary
}
```

---

## 2. Typography Hierarchy

### Font Family: `Outfit` & `Inter`
- **Display Large**: 32pt, Bold (700), Line Height 1.2 — Hero Headers & VIP Splash
- **Title Large**: 22pt, Semi-Bold (600), Line Height 1.3 — Screen Headers & Modal Titles
- **Title Medium**: 18pt, Semi-Bold (600), Line Height 1.3 — Character Card Names
- **Body Large**: 16pt, Regular (400), Line Height 1.5 — AI Chat Message Balloons
- **Body Medium**: 14pt, Regular (400), Line Height 1.4 — Secondary Information & Card Descriptions
- **Caption / Label**: 12pt, Medium (500), Line Height 1.3 — Energy counters, tags & timestamps

---

## 3. UI Component Specifications

### Glassmorphic Card Container (`GlassCard`)
- **Backdrop Filter**: `ImageFilter.blur(sigmaX: 16.0, sigmaY: 16.0)`
- **Background**: `AppPalette.surfaceTranslucent`
- **Border**: `1.0px` solid `AppPalette.borderLight`
- **Corner Radius**: `20.0px`
- **Shadow**: `BoxShadow(color: Color(0x40000000), blurRadius: 24.0, offset: Offset(0, 8))`

### Primary Gradient Action Button
- **Gradient**: `LinearGradient(colors: [AppPalette.primary, AppPalette.primaryLight])`
- **Corner Radius**: `16.0px`
- **Padding**: `16.0px` vertical, `24.0px` horizontal
- **Haptic Feedback**: Haptic light impact on press

### Chat Message Bubbles
- **Companion Balloon (Left)**: Dark glassmorphic background with subtle border, left-aligned, accompanied by circular companion avatar thumbnail.
- **User Balloon (Right)**: Neon gradient pink-to-purple background, right-aligned with subtle drop shadow.

---

## 4. Admin Operator Vault (`admin/`) Design System

### LuxAuto Dark Theme
- **Background Canvas**: `#0B0C11`
- **Glass Container**: `backdrop-blur-xl bg-[#13141F]/80 border border-white/[0.08]`
- **Golden Sparkline Accents**: `#F59E0B`
- **Live Clock Bar**: Real-time ticking header clock with Superuser gold crown badge.
