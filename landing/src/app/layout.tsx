import type { Metadata, Viewport } from "next";
import { Inter, Outfit } from "next/font/google";
import "./globals.css";
import { APP_CONFIG } from "@/lib/config";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const outfit = Outfit({
  subsets: ["latin"],
  variable: "--font-outfit",
  display: "swap",
});

export const viewport: Viewport = {
  themeColor: "#07070D",
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export const metadata: Metadata = {
  title: "Lashara — Meet Your AI Companion",
  description:
    "Discover AI characters with distinct personalities, stories, and conversations made to feel personal. Start chatting free today.",
  keywords: [
    "AI Companion",
    "Anime AI Chat",
    "Roleplay AI",
    "Virtual Companion",
    "Interactive AI Characters",
    "Lashara",
    "Anime Chatbot",
  ],
  authors: [{ name: "Lashara Team" }],
  metadataBase: new URL(APP_CONFIG.appUrl),
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    locale: "en_US",
    url: APP_CONFIG.appUrl,
    siteName: "Lashara AI Companion",
    title: "Lashara — Meet Your AI Companion",
    description:
      "Discover AI characters with unique personalities and start conversations that feel personal.",
    images: [
      {
        url: "/images/lashara_banner.jpg",
        width: 1200,
        height: 600,
        alt: "Lashara AI Companion — Meet Your AI Friends",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Lashara — Meet Your AI Companion",
    description:
      "Discover AI characters with unique personalities and start conversations that feel personal.",
    creator: "@lashara_ai",
    images: ["/images/lashara_banner.jpg"],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-video-preview": -1,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${inter.variable} ${outfit.variable} dark`}>
      <body className="min-h-screen bg-background font-sans antialiased text-white selection:bg-primary selection:text-white">
        {children}
      </body>
    </html>
  );
}
