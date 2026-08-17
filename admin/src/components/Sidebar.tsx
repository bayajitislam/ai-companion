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
} from "lucide-react";

const navSections = [
  {
    title: "[OVERVIEW]",
    items: [
      { name: "System Overview", href: "/", icon: BarChart3 },
    ],
  },
  {
    title: "[USERS & SAFETY]",
    items: [
      { name: "User Management", href: "/users", icon: Users },
      { name: "Safety Reports", href: "/reports", icon: ShieldAlert },
    ],
  },
  {
    title: "[CONTENT & CHARACTERS]",
    items: [
      { name: "System Characters", href: "/characters", icon: Sparkles },
    ],
  },
  {
    title: "[SECURITY & VAULT]",
    items: [
      { name: "AI Chat Studio", href: "/chat", icon: MessageSquareText },
      { name: "Remote Config Vault", href: "/config", icon: Settings2 },
      { name: "Security & Audit Logs", href: "/logs", icon: ShieldCheck },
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
    <aside className="w-64 bg-[#0C0C10]/95 backdrop-blur-md text-zinc-300 border-r border-zinc-800/80 flex flex-col h-screen sticky top-0 z-20 shadow-2xl flex-shrink-0 font-sans">
      {/* Brand Header */}
      <div className="p-6 border-b border-zinc-800/80 flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-600 via-indigo-600 to-violet-600 flex items-center justify-center shadow-lg shadow-cyan-500/20 border border-cyan-400/30">
          <Bot className="w-6 h-6 text-white" />
        </div>
        <div>
          <h1 className="font-black text-lg text-white tracking-tight font-mono">{BRAND_CONFIG.appName}</h1>
          <span className="text-[10px] text-cyan-400 font-mono font-bold tracking-widest uppercase flex items-center gap-1">
            <Terminal className="w-3 h-3 text-cyan-500" />
            Vault Console
          </span>
        </div>
      </div>

      {/* Categorized Navigation */}
      <nav className="flex-1 p-4 space-y-6 overflow-y-auto">
        {navSections.map((sec) => (
          <div key={sec.title} className="space-y-1.5">
            <span className="px-3 text-[10px] font-mono font-bold text-zinc-500 tracking-wider block mb-2">
              {sec.title}
            </span>
            {sec.items.map((item) => {
              const isActive = pathname === item.href;
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-bold transition-all duration-200 ${
                    isActive
                      ? "bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 shadow-md shadow-cyan-500/10 font-mono"
                      : "text-zinc-400 hover:text-white hover:bg-zinc-800/60"
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? "text-cyan-400" : "text-zinc-500"}`} />
                  {item.name}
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
          className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-mono font-bold text-rose-400 hover:bg-rose-500/10 transition-colors border border-transparent hover:border-rose-500/20"
        >
          <LogOut className="w-4 h-4" />
          Disconnect Session
        </button>
      </div>
    </aside>
  );
}
