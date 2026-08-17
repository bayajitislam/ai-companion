"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BRAND_CONFIG } from "@/lib/brand";
import {
  BarChart3,
  Settings2,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Users,
  LogOut,
  Bot,
  MessageSquareText,
  Terminal,
  Activity,
} from "lucide-react";

const navSections = [
  {
    title: "OPERATOR ANALYTICS",
    items: [
      { name: "System Overview", href: "/", icon: BarChart3 },
    ],
  },
  {
    title: "WAIFU & CHAT CONTROL",
    items: [
      { name: "Waifu Characters", href: "/characters", icon: Sparkles },
      { name: "AI Chat Sandbox", href: "/chat", icon: MessageSquareText },
    ],
  },
  {
    title: "ACCOUNTS & SAFETY",
    items: [
      { name: "User Accounts", href: "/users", icon: Users },
      { name: "Safety & Reports", href: "/reports", icon: ShieldAlert },
    ],
  },
  {
    title: "REMOTE VAULT & LOGS",
    items: [
      { name: "Remote Config Vault", href: "/config", icon: Settings2 },
      { name: "Telemetry & Security", href: "/logs", icon: ShieldCheck },
    ],
  },
];

export default function Sidebar() {
  const pathname = usePathname();

  const handleLogout = () => {
    localStorage.removeItem("admin_token");
    window.location.href = "/login";
  };

  return (
    <aside className="w-64 bg-[#08080C]/95 backdrop-blur-xl text-zinc-300 border-r border-zinc-800/80 flex flex-col h-screen sticky top-0 z-20 shadow-2xl flex-shrink-0 font-sans">
      {/* Brand Header */}
      <div className="p-5 border-b border-zinc-800/80 flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 via-indigo-600 to-rose-500 flex items-center justify-center shadow-lg shadow-cyan-500/20 border border-cyan-400/40 relative">
          <Bot className="w-6 h-6 text-white" />
          <span className="absolute -top-1 -right-1 w-3 h-3 rounded-full bg-emerald-400 border-2 border-[#08080C] animate-pulse" />
        </div>
        <div>
          <h1 className="font-black text-base text-white tracking-tight font-mono flex items-center gap-1.5">
            <span>{BRAND_CONFIG.appName}</span>
            <span className="text-[9px] px-1.5 py-0.2 rounded bg-cyan-500/20 text-cyan-400 border border-cyan-500/40">V1</span>
          </h1>
          <span className="text-[10px] text-zinc-400 font-mono flex items-center gap-1">
            <Terminal className="w-3 h-3 text-cyan-400" />
            Operator Vault
          </span>
        </div>
      </div>

      {/* Categorized Navigation */}
      <nav className="flex-1 p-4 space-y-6 overflow-y-auto">
        {navSections.map((sec) => (
          <div key={sec.title} className="space-y-1.5">
            <span className="px-3 text-[9px] font-mono font-black text-zinc-500 tracking-wider block mb-2 uppercase">
              {sec.title}
            </span>
            {sec.items.map((item) => {
              const isActive = pathname === item.href;
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-bold transition-all duration-200 ${
                    isActive
                      ? "bg-cyan-500/10 text-cyan-400 border border-cyan-500/40 shadow-lg shadow-cyan-500/10 font-mono"
                      : "text-zinc-400 hover:text-white hover:bg-zinc-800/60"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <Icon className={`w-4 h-4 ${isActive ? "text-cyan-400" : "text-zinc-500"}`} />
                    <span>{item.name}</span>
                  </div>
                  {isActive && <Activity className="w-3 h-3 text-cyan-400 animate-pulse" />}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      {/* Footer / Logout */}
      <div className="p-4 border-t border-zinc-800/80">
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3.5 py-2.5 rounded-xl text-xs font-mono font-bold text-rose-400 bg-rose-500/5 hover:bg-rose-500/15 transition-all border border-rose-500/20"
        >
          <LogOut className="w-4 h-4" />
          Disconnect Session
        </button>
      </div>
    </aside>
  );
}
