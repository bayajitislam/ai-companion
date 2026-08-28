"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Bot, Loader2, Sparkles } from "lucide-react";
import Sidebar from "@/components/Sidebar";
import Header from "@/components/Header";

export default function AuthGuard({ children }: { children: React.ReactNode }) {
  const pathname   = usePathname();
  const router     = useRouter();
  const [authorized, setAuthorized] = useState(false);
  const [loading,    setLoading]    = useState(true);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  useEffect(() => {
    if (pathname === "/login") {
      setLoading(false);
      setAuthorized(true);
      return;
    }

    const checkAuth = async () => {
      const token = localStorage.getItem("admin_token");
      if (!token) {
        setAuthorized(false);
        setLoading(false);
        router.push("/login");
        return;
      }

      try {
        const res = await api.get("/auth/me");
        if (res.data.is_superuser) {
          localStorage.setItem("admin_user", JSON.stringify(res.data));
          setAuthorized(true);
        } else {
          localStorage.removeItem("admin_token");
          localStorage.removeItem("admin_user");
          setAuthorized(false);
          router.push("/login");
        }
      } catch {
        localStorage.removeItem("admin_token");
        localStorage.removeItem("admin_user");
        setAuthorized(false);
        router.push("/login");
      } finally {
        setLoading(false);
      }
    };

    checkAuth();
  }, [pathname, router]);

  // Close mobile sidebar on route change
  useEffect(() => {
    setMobileSidebarOpen(false);
  }, [pathname]);

  // Login page: full-screen standalone
  if (pathname === "/login") {
    return <>{children}</>;
  }

  // Auth loading state — Ultra-Sleek Linear/Vercel Cinematic Minimalist Loader
  if (loading) {
    return (
      <div className="min-h-screen bg-[#050507] text-white flex flex-col items-center justify-center relative overflow-hidden select-none">
        {/* Top Spotlight Flare */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-gradient-to-b from-indigo-500/10 via-purple-500/5 to-transparent blur-3xl pointer-events-none" />

        {/* Center Minimalist Floating Orb */}
        <div className="relative z-10 flex flex-col items-center">
          {/* Orbital Dual Rings */}
          <div className="relative w-20 h-20 flex items-center justify-center mb-8">
            {/* Outer Breathing Ring */}
            <div className="absolute inset-0 rounded-full border border-indigo-500/20 animate-ping opacity-20" />
            {/* Spinning Gradient Ring */}
            <div className="absolute inset-0 rounded-full border border-transparent border-t-indigo-500 border-r-purple-500/40 animate-spin" style={{ animationDuration: "1.2s" }} />
            {/* Inner Static Glow Ring */}
            <div className="absolute inset-2 rounded-full border border-zinc-800 bg-zinc-950/80 flex items-center justify-center shadow-inner">
              <Sparkles className="w-5 h-5 text-indigo-400 animate-pulse" />
            </div>
          </div>

          {/* Minimalist Brand Typography */}
          <div className="space-y-3 text-center">
            <h1 className="text-sm font-semibold tracking-[0.35em] text-zinc-200 uppercase font-mono">
              LASHARA
            </h1>

            {/* Minimalist Status Capsule */}
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-zinc-900/90 border border-zinc-800/80 shadow-lg">
              <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-ping" />
              <span className="text-[11px] font-mono text-zinc-400 tracking-wider">
                VERIFYING CREDENTIALS
              </span>
            </div>
          </div>
        </div>

        {/* Bottom Minimalist Status Line */}
        <div className="absolute bottom-10 left-1/2 -translate-x-1/2 flex items-center gap-2 text-[10px] font-mono text-zinc-600 tracking-widest uppercase">
          <span className="w-1 h-1 rounded-full bg-emerald-500" />
          <span>ENCRYPTED WORKSPACE</span>
        </div>
      </div>
    );
  }

  if (!authorized) {
    return null;
  }

  return (
    <div className="flex min-h-screen relative z-10 w-full">
      <Sidebar
        mobileOpen={mobileSidebarOpen}
        onMobileClose={() => setMobileSidebarOpen(false)}
      />
      <div className="flex-1 flex flex-col min-w-0">
        <Header onMobileMenuOpen={() => setMobileSidebarOpen(true)} />
        <main className="flex-1 p-4 md:p-6 lg:p-8 overflow-y-auto w-full">
          {children}
        </main>
      </div>
    </div>
  );
}
