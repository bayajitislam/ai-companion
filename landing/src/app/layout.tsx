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
  title: "Lashara — Meet Your AI Companion & Anime Roleplay Characters",
  description:
    "Discover intelligent AI companions with distinct anime personalities, heartfelt stories, and deep conversational memory. Free download on Android.",
  keywords: [
    "AI Companion",
    "Anime AI Chat",
    "Roleplay AI",
    "Virtual AI Companion",
    "Anime Character Chatbot",
    "Lashara AI",
    "AI Girlfriend Roleplay",
    "Character AI Alternative",
  ],
  authors: [{ name: "Lashara Team", url: APP_CONFIG.appUrl }],
  creator: "Lashara",
  publisher: "Lashara",
  metadataBase: new URL(APP_CONFIG.appUrl),
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    locale: "en_US",
    url: APP_CONFIG.appUrl,
    siteName: "Lashara AI Companion",
    title: "Lashara — Meet Your AI Companion & Anime Roleplay Characters",
    description:
      "Expressive AI characters with heartfelt personalities, persistent long-term memory, and natural anime roleplay conversations.",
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
    title: "Lashara — Meet Your AI Companion & Anime Roleplay Characters",
    description:
      "Expressive AI characters with heartfelt personalities and natural anime roleplay conversations.",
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

const jsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "SoftwareApplication",
      "name": "Lashara AI Companion",
      "operatingSystem": "ANDROID",
      "applicationCategory": "EntertainmentApplication",
      "offers": {
        "@type": "Offer",
        "price": "0",
        "priceCurrency": "USD",
      },
      "aggregateRating": {
        "@type": "AggregateRating",
        "ratingValue": "4.9",
        "ratingCount": "1250",
      },
      "downloadUrl": APP_CONFIG.playStoreUrl,
    },
    {
      "@type": "WebSite",
      "url": APP_CONFIG.appUrl,
      "name": "Lashara",
      "description": "Expressive AI characters with distinct anime personalities and heartfelt roleplay.",
    },
    {
      "@type": "Organization",
      "name": "Lashara",
      "url": APP_CONFIG.appUrl,
      "logo": `${APP_CONFIG.appUrl}/images/lashara_logo.jpg`,
      "sameAs": [
        APP_CONFIG.twitterUrl,
        APP_CONFIG.discordUrl,
        APP_CONFIG.githubUrl,
      ],
    },
  ],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${inter.variable} ${outfit.variable} dark`}>
      <head>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
        />
      </head>
      <body className="min-h-screen bg-background font-sans antialiased text-white selection:bg-primary selection:text-white">
        {children}
      </body>
    </html>
  );
}
