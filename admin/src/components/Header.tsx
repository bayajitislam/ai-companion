"use client";

import { ShieldCheck, Terminal, Cpu, RefreshCw, Radio } from "lucide-react";
import ThemeToggle from "@/components/ui/ThemeToggle";

export default function Header() {
  return (
    <header className="h-16 bg-[#08080C]/90 backdrop-blur-xl border-b border-zinc-800/80 px-6 md:px-8 flex items-center justify-between sticky top-0 z-10 font-mono text-xs">
      <div className="flex items-center gap-3">
        <span className="relative flex h-2.5 w-2.5">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
        </span>
        <span className="text-emerald-400 font-bold tracking-wide flex items-center gap-1.5">
          <Radio className="w-3.5 h-3.5 text-emerald-400" />
          <span>FASTAPI CLUSTER: ONLINE 200 OK</span>
        </span>
      </div>

      <div className="flex items-center gap-4">
        <div className="hidden md:flex items-center gap-2 text-zinc-400 text-[11px] bg-zinc-950/80 px-3 py-1.5 rounded-lg border border-zinc-800">
          <Cpu className="w-3.5 h-3.5 text-cyan-400 animate-pulse" />
          <span className="text-zinc-300">GEMINI + MULTI-PROVIDER AI GATEWAY</span>
        </div>
        <ThemeToggle />
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 font-bold shadow-md shadow-cyan-500/5">
          <ShieldCheck className="w-4 h-4 text-cyan-400" />
          <span>SUPERUSER AUTHENTICATED</span>
        </div>
      </div>
    </header>
  );
}
