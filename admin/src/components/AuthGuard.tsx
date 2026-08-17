"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Bot, Terminal, ShieldCheck } from "lucide-react";
import Sidebar from "@/components/Sidebar";
import Header from "@/components/Header";

export default function AuthGuard({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [authorized, setAuthorized] = useState(false);
  const [loading, setLoading] = useState(true);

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
          setAuthorized(true);
        } else {
          localStorage.removeItem("admin_token");
          setAuthorized(false);
          router.push("/login");
        }
      } catch (err) {
        localStorage.removeItem("admin_token");
        setAuthorized(false);
        router.push("/login");
      } finally {
        setLoading(false);
      }
    };

    checkAuth();
  }, [pathname, router]);

  // Login page gets full standalone screen without sidebar and top header bar
  if (pathname === "/login") {
    return <>{children}</>;
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-[#09090B] flex flex-col items-center justify-center gap-4 text-zinc-400 font-mono relative z-20">
        <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-cyan-600 via-indigo-600 to-purple-600 flex items-center justify-center shadow-xl shadow-cyan-500/20 border border-cyan-400/30 animate-pulse">
          <Bot className="w-8 h-8 text-white" />
        </div>
        <div className="flex items-center gap-2.5 text-xs font-bold text-cyan-400">
          <Terminal className="w-4 h-4 text-cyan-400 animate-spin" />
          <span>[VERIFYING_SUPERUSER_IAM_PRIVILEGES...]</span>
        </div>
      </div>
    );
  }

  if (!authorized) {
    return null;
  }

  return (
    <div className="flex min-h-screen relative z-10 w-full">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header />
        <main className="flex-1 p-6 md:p-8 overflow-y-auto w-full">
          {children}
        </main>
      </div>
    </div>
  );
}
