import type { Metadata } from "next";
import "./globals.css";
import AuthGuard from "@/components/AuthGuard";
import CyberBackground from "@/components/ui/CyberBackground";

export const metadata: Metadata = {
  title: "Lashara — Anime AI Characters | Admin Vault",
  description: "Meet someone worth talking to. Executive control center for Lashara Anime AI Characters platform.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased bg-[var(--background)] text-[var(--foreground)] min-h-screen relative font-sans selection:bg-indigo-500/20 selection:text-indigo-600 dark:selection:text-indigo-300">
        <AuthGuard>
          {children}
        </AuthGuard>
      </body>
    </html>
  );
}
