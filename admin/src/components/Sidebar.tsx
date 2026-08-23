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
  BookOpen,
  Bell,
  X,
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
      { name: "AI Chat Sandbox",  href: "/chat",       icon: MessageSquare },
    ],
  },
  {
    title: "Users & Safety",
    items: [
      { name: "User Accounts",   href: "/users",   icon: Users },
      { name: "Safety Reports",  href: "/reports", icon: ShieldAlert },
    ],
  },
  {
    title: "Marketing & Engagement",
    items: [
      { name: "Push Notifications", href: "/notifications", icon: Bell },
    ],
  },
  {
    title: "Infrastructure",
    items: [
      { name: "Remote Config",      href: "/config", icon: Settings },
      { name: "Security & Audit",   href: "/logs",   icon: ShieldCheck },
    ],
  },
  {
    title: "Documentation",
    items: [
      { name: "Payments & RevenueCat", href: "/docs/revenuecat", icon: BookOpen },
    ],
  },
];

interface SidebarProps {
  mobileOpen?: boolean;
  onMobileClose?: () => void;
}

export default function Sidebar({ mobileOpen = false, onMobileClose }: SidebarProps) {
  const pathname = usePathname();

  const handleLogout = () => {
    localStorage.removeItem("admin_token");
    window.location.href = "/login";
  };

  const sidebarContent = (
    <aside
      className="w-64 bg-[var(--sidebar-bg)] text-zinc-300 border-r border-[var(--sidebar-border)] flex flex-col h-full flex-shrink-0"
      aria-label="Admin navigation"
    >
      {/* Brand Header */}
      <div className="p-5 border-b border-[var(--sidebar-border)] flex items-center gap-3 flex-shrink-0">
        <div className="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center text-white flex-shrink-0 shadow-sm">
          <Bot className="w-5 h-5" />
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <h1 className="font-bold text-sm text-white tracking-tight truncate">
              {BRAND_CONFIG.appName}
            </h1>
            <span className="text-[10px] px-1.5 py-0.5 rounded-md bg-zinc-800 text-zinc-400 border border-zinc-700 font-mono flex-shrink-0">
              Admin
            </span>
          </div>
          <p className="text-[11px] text-zinc-500 font-normal truncate">Operator Console</p>
        </div>

        {/* Mobile close button */}
        {onMobileClose && (
          <button
            onClick={onMobileClose}
            className="ml-auto p-1 text-zinc-500 hover:text-white transition-colors rounded-lg md:hidden"
            aria-label="Close navigation"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-5 overflow-y-auto">
        {navSections.map((sec) => (
          <div key={sec.title} className="space-y-0.5">
            <span className="px-3 text-[10px] font-semibold text-zinc-600 uppercase tracking-widest block mb-1.5">
              {sec.title}
            </span>
            {sec.items.map((item) => {
              const isActive = pathname === item.href;
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onMobileClose}
                  aria-current={isActive ? "page" : undefined}
                  className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium transition-all ${
                    isActive
                      ? "bg-indigo-500/12 text-indigo-400 border border-indigo-500/20"
                      : "text-zinc-400 hover:text-white hover:bg-zinc-800/50 border border-transparent"
                  }`}
                >
                  <Icon
                    className={`w-4 h-4 flex-shrink-0 ${
                      isActive ? "text-indigo-400" : "text-zinc-500"
                    }`}
                  />
                  <span>{item.name}</span>
                  {isActive && (
                    <span className="ml-auto w-1.5 h-1.5 rounded-full bg-indigo-400 flex-shrink-0" />
                  )}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      {/* Footer / Logout */}
      <div className="p-3 border-t border-[var(--sidebar-border)] flex-shrink-0">
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-medium text-zinc-500 hover:text-rose-400 hover:bg-rose-500/10 transition-all border border-transparent hover:border-rose-500/20"
          aria-label="Sign out of admin panel"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>Disconnect Session</span>
        </button>
      </div>
    </aside>
  );

  return (
    <>
      {/* Desktop: sticky sidebar */}
      <div className="hidden md:flex h-screen sticky top-0 z-20 flex-shrink-0">
        {sidebarContent}
      </div>

      {/* Mobile: overlay drawer */}
      {mobileOpen && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm md:hidden"
            onClick={onMobileClose}
            aria-hidden="true"
          />
          {/* Drawer */}
          <div className="fixed inset-y-0 left-0 z-50 flex md:hidden h-full slide-in-top">
            {sidebarContent}
          </div>
        </>
      )}
    </>
  );
}
