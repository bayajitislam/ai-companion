"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Cpu, Radio, Zap, Menu } from "lucide-react";
import ThemeToggle from "@/components/ui/ThemeToggle";
import { ShieldCheck } from "lucide-react";

interface HeaderProps {
  onMobileMenuOpen?: () => void;
}

export default function Header({ onMobileMenuOpen }: HeaderProps) {
  const [latencyMs, setLatencyMs] = useState<number | null>(null);
  const [isOnline, setIsOnline]   = useState<boolean | null>(null);

  useEffect(() => {
    let isMounted = true;
    const checkLatency = async () => {
      const start = performance.now();
      try {
        await api.get("/health");
        const end = performance.now();
        if (isMounted) {
          setLatencyMs(Math.round(end - start));
          setIsOnline(true);
        }
      } catch {
        if (isMounted) {
          setLatencyMs(null);
          setIsOnline(false);
        }
      }
    };

    checkLatency();
    const interval = setInterval(checkLatency, 15000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  const statusColor = isOnline === null
    ? "bg-zinc-500"
    : isOnline
    ? "bg-emerald-500"
    : "bg-rose-500";

  const statusLabel = isOnline === null
    ? "Connecting..."
    : isOnline
    ? "FastAPI Operational"
    : "Backend Unreachable";

  return (
    <header className="h-14 bg-[var(--surface)] border-b border-[var(--sidebar-border)] px-4 md:px-6 flex items-center justify-between sticky top-0 z-10 flex-shrink-0">
      {/* Left: mobile menu + status */}
      <div className="flex items-center gap-3">
        {/* Mobile hamburger */}
        <button
          onClick={onMobileMenuOpen}
          className="md:hidden p-2 -ml-1 rounded-xl text-zinc-400 hover:text-white hover:bg-zinc-800/60 transition-all"
          aria-label="Open navigation menu"
        >
          <Menu className="w-4 h-4" />
        </button>

        {/* Live status indicator */}
        <div className="flex items-center gap-2">
          <span className="relative flex h-2 w-2 flex-shrink-0">
            {isOnline && (
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-60" />
            )}
            <span className={`relative inline-flex rounded-full h-2 w-2 ${statusColor}`} />
          </span>
          <span className="hidden sm:flex items-center gap-1.5 text-xs text-zinc-400 font-medium">
            <Radio className="w-3.5 h-3.5 text-zinc-500" />
            <span>{statusLabel}</span>
          </span>
          {latencyMs !== null && (
            <span className="hidden sm:flex px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px] font-mono font-bold items-center gap-1">
              <Zap className="w-2.5 h-2.5" />
              {latencyMs} ms
            </span>
          )}
        </div>
      </div>

      {/* Right: status pills + theme toggle */}
      <div className="flex items-center gap-2.5">
        <div className="hidden md:flex items-center gap-1.5 text-[var(--muted)] text-xs bg-[var(--surface-input)] px-3 py-1.5 rounded-lg border border-[var(--border)]">
          <Cpu className="w-3.5 h-3.5 text-indigo-500" />
          <span>AI Gateway Active</span>
        </div>

        <ThemeToggle />

        <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] text-xs font-medium">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-500 flex-shrink-0" />
          <span className="hidden sm:inline">Admin Superuser</span>
        </div>
      </div>
    </header>
  );
}
