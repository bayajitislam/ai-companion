/**
 * Centralized Application Links & Deep-Link Constants for Lashara Landing Page.
 */
export const APP_CONFIG = {
  appName: "Lashara",
  tagline: "Meet someone who gets you.",
  description:
    "AI companions with unique personalities, stories, and conversations made to feel personal.",
  appUrl: process.env.NEXT_PUBLIC_APP_URL || "https://lashara.lotsofnetwork.com",
  apiUrl: process.env.NEXT_PUBLIC_API_URL || "https://lashara.lotsofnetwork.com/api/v1",
  playStoreUrl: process.env.NEXT_PUBLIC_PLAY_STORE_URL || "https://play.google.com/store/apps/details?id=com.lashara.ai",
  appStoreUrl: process.env.NEXT_PUBLIC_APP_STORE_URL || "#",
  githubUrl: "https://github.com/bayajitislam/lashara",
  twitterUrl: "https://twitter.com/lashara_ai",
  discordUrl: "https://discord.gg/lashara",
  supportEmail: "lasharaxai@gmail.com",
  routes: {
    downloadApp: process.env.NEXT_PUBLIC_PLAY_STORE_URL || "https://play.google.com/store/apps/details?id=com.lashara.ai",
    startChat: process.env.NEXT_PUBLIC_PLAY_STORE_URL || "https://play.google.com/store/apps/details?id=com.lashara.ai",
    exploreCharacters: "#characters",
    features: "#features",
    chatPreview: "#preview",
    categories: "#categories",
    howItWorks: "#how-it-works",
    vip: "#vip",
    faq: "#faq",
    privacy: "/privacy",
    terms: "/terms",
    deleteAccount: "/delete-account",
  },
};
