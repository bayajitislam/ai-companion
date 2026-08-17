"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BRAND_CONFIG } from "@/lib/brand";
import {
  LayoutDashboard,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Users,
  LogOut,
  Bot,
  MessageSquare,
  ChevronRight,
} from "lucide-react";

const navSections = [
  {
    title: "Analytics",
    items: [
      { name: "System Overview", href: "/", icon: LayoutDashboard },
    ],
  },
  {
    title: "Characters & Chat",
    items: [
      { name: "Waifu Characters", href: "/characters", icon: Sparkles },
      { name: "AI Chat Sandbox", href: "/chat", icon: MessageSquare },
    ],
  },
  {
    title: "Users & Safety",
    items: [
      { name: "User Accounts", href: "/users", icon: Users },
      { name: "Safety Reports", href: "/reports", icon: ShieldAlert },
    ],
  },
  {
    title: "Infrastructure",
    items: [
      { name: "Remote Config", href: "/config", icon: Settings },
      { name: "Security & Audit", href: "/logs", icon: ShieldCheck },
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
    <aside className="w-64 bg-[#0D0D10] text-zinc-300 border-r border-[#1F1F23] flex flex-col h-screen sticky top-0 z-20 flex-shrink-0 font-sans">
      {/* Brand Header */}
      <div className="p-5 border-b border-[#1F1F23] flex items-center gap-3">
        <div className="w-9 h-9 rounded-lg bg-indigo-600 flex items-center justify-center text-white shadow-sm">
          <Bot className="w-5 h-5" />
        </div>
        <div>
          <div className="flex items-center gap-1.5">
            <h1 className="font-bold text-sm text-white tracking-tight">{BRAND_CONFIG.appName}</h1>
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400 border border-zinc-700 font-mono">
              Admin
            </span>
          </div>
          <p className="text-[11px] text-zinc-500 font-normal">Operator Console</p>
        </div>
      </div>

      {/* Categorized Navigation */}
      <nav className="flex-1 p-3 space-y-5 overflow-y-auto">
        {navSections.map((sec) => (
          <div key={sec.title} className="space-y-1">
            <span className="px-3 text-[11px] font-semibold text-zinc-500 tracking-tight block mb-1">
              {sec.title}
            </span>
            {sec.items.map((item) => {
              const isActive = pathname === item.href;
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                    isActive
                      ? "bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 font-semibold"
                      : "text-zinc-400 hover:text-white hover:bg-zinc-800/50"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <Icon className={`w-4 h-4 ${isActive ? "text-indigo-400" : "text-zinc-400"}`} />
                    <span>{item.name}</span>
                  </div>
                  {isActive && <ChevronRight className="w-3.5 h-3.5 text-indigo-400/70" />}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      {/* Footer / Logout */}
      <div className="p-3 border-t border-[#1F1F23]">
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-zinc-400 hover:text-rose-400 hover:bg-rose-500/10 transition-all border border-transparent hover:border-rose-500/20"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>Disconnect Session</span>
        </button>
      </div>
    </aside>
  );
}
