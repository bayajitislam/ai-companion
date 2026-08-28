"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Bot, Loader2 } from "lucide-react";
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

  // Auth loading state
  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--background)] flex flex-col items-center justify-center gap-4 relative z-20">
        <div className="w-14 h-14 rounded-2xl bg-indigo-600 flex items-center justify-center shadow-xl shadow-indigo-500/20 border border-indigo-400/20">
          <Bot className="w-8 h-8 text-white" />
        </div>
        <div className="flex flex-col items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
          <span className="text-xs text-zinc-500">Verifying admin credentials...</span>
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
