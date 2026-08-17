"use client";

import { ShieldCheck, Cpu, Radio } from "lucide-react";
import ThemeToggle from "@/components/ui/ThemeToggle";

export default function Header() {
  return (
    <header className="h-14 bg-[#0D0D10] border-b border-[#1F1F23] px-6 md:px-8 flex items-center justify-between sticky top-0 z-10 text-xs font-sans">
      <div className="flex items-center gap-2.5">
        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
        </span>
        <span className="text-zinc-300 font-medium text-xs flex items-center gap-1.5">
          <Radio className="w-3.5 h-3.5 text-emerald-400" />
          <span>FastAPI Cluster Operational</span>
        </span>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden md:flex items-center gap-2 text-zinc-400 text-xs bg-zinc-900/80 px-3 py-1 rounded-md border border-zinc-800">
          <Cpu className="w-3.5 h-3.5 text-indigo-400" />
          <span>AI Gateway Active</span>
        </div>
        <ThemeToggle />
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-zinc-900 border border-zinc-800 text-zinc-300 text-xs font-medium">
          <ShieldCheck className="w-3.5 h-3.5 text-indigo-400" />
          <span>Superuser</span>
        </div>
      </div>
    </header>
  );
}
