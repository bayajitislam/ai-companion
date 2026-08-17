# Luma / AI Companion Design System & Token Specification

This document defines the single source of truth for design tokens, typography, visual hierarchy, and UI guidelines shared across the **Flutter Mobile Application** and **Next.js Admin Dashboard**.

---

## 🏷️ Brand Identity & App Name Configuration

The default brand name is **Luma**, but all components, titles, and headers pull from a single brand token configuration variable so the application name can be rebranded in 1 click.

```yaml
brand:
  name: "Luma"
  tagline: "Meet characters. Start conversations. Build connections."
  primary: "#7C5CFC"       # Deep Violet
  primarySoft: "#A78BFA"   # Lavender
  accent: "#F472B6"        # Rose
  accentSoft: "#F9A8D4"    # Pink
  gradient: "linear-gradient(135deg, #7C5CFC 0%, #F472B6 100%)"
```

---

## 🎨 Palette Specification

### 📱 Flutter Mobile Theme

#### Dark Theme (Hero Experience)
- **Background**: `#0B0A10`
- **Surface**: `#13111B`
- **Surface Elevated**: `#1B1726`
- **Primary**: `#7C5CFC`
- **Primary Light**: `#A78BFA`
- **Accent**: `#F472B6`
- **Text Primary**: `#F8F7FC`
- **Text Secondary**: `#A9A5B5`
- **Text Muted**: `#716D7D`
- **Border**: `#292534`
- **Divider**: `#211E2A`

#### Light Theme
- **Background**: `#FAF9FC`
- **Surface**: `#FFFFFF`
- **Primary**: `#6D4AFF`
- **Accent**: `#E85D9E`
- **Text Primary**: `#18151F`
- **Text Secondary**: `#625D6D`
- **Text Muted**: `#8D8798`
- **Border**: `#E9E5EF`

---

### 🧑‍💼 Admin Dashboard Theme (SaaS Operator Palette)

#### Dark Theme
- **App Background**: `#09090B`
- **Sidebar**: `#111113`
- **Card / Surface**: `#18181B`
- **Card Elevated**: `#1F1F23`
- **Primary**: `#7C5CFC`
- **Primary Hover**: `#8B70FF`
- **Text Primary**: `#FAFAFA`
- **Text Secondary**: `#A1A1AA`
- **Text Muted**: `#71717A`
- **Border**: `#27272A`
- **Divider**: `#222225`

#### Light Theme
- **App Background**: `#F6F6F8`
- **Sidebar**: `#FFFFFF`
- **Card**: `#FFFFFF`
- **Card Hover**: `#FAFAFC`
- **Primary**: `#6D4AFF`
- **Text Primary**: `#18181B`
- **Text Secondary**: `#52525B`
- **Text Muted**: `#71717A`
- **Border**: `#E4E4E7`

---

## 📐 Border Radius Tokens

- **Small**: `8px`
- **Medium**: `12px`
- **Large**: `16px`
- **Card**: `18px`
- **Hero**: `24px`
- **Pill**: `999px`

---

## 🗂️ Categorized Admin Navigation Structure

```text
LUMA
────────────────
Overview

USERS
Users
Reports

CONTENT
Characters
Conversations

AI
AI Overview
AI Costs
Model Settings

MONETIZATION
Ads

SYSTEM
Configuration
System Health
Audit Logs

────────────────
Settings
Admin Profile
```
