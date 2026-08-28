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
  Bell,
  X,
  CreditCard,
  Crown,
  TrendingUp,
  DollarSign,
  Cpu,
  Filter,
  BarChart3,
  Activity,
} from "lucide-react";

const navSections = [
  {
    title: "OVERVIEW",
    items: [
      { name: "Dashboard", href: "/", icon: LayoutDashboard },
    ],
  },
  {
    title: "MANAGE",
    items: [
      { name: "Users", href: "/users", icon: Users },
      { name: "Characters", href: "/characters", icon: Sparkles },
      { name: "Reports", href: "/reports", icon: ShieldAlert },
    ],
  },
  {
    title: "REVENUE",
    items: [
      { name: "Payments", href: "/payments", icon: CreditCard },
      { name: "VIP Subscriptions", href: "/subscriptions", icon: Crown },
    ],
  },
  {
    title: "ANALYTICS",
    items: [
      { name: "Users & Growth", href: "/analytics/users", icon: TrendingUp },
      { name: "Revenue", href: "/analytics/revenue", icon: DollarSign },
      { name: "AI Usage", href: "/analytics/ai", icon: Cpu },
      { name: "Guest Funnel", href: "/analytics/guest-funnel", icon: Filter },
      { name: "Characters", href: "/analytics/characters", icon: BarChart3 },
    ],
  },
  {
    title: "ENGAGEMENT",
    items: [
      { name: "Notifications", href: "/notifications", icon: Bell },
    ],
  },
  {
    title: "SYSTEM",
    items: [
      { name: "Configuration", href: "/config", icon: Settings },
      { name: "System Health", href: "/health", icon: Activity },
      { name: "Audit Logs", href: "/logs", icon: ShieldCheck },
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
      className="w-64 bg-[var(--sidebar-bg)] text-[var(--foreground)] border-r border-[var(--sidebar-border)] flex flex-col h-full flex-shrink-0 select-none"
      aria-label="Admin navigation"
    >
      {/* Brand Header */}
      <div className="p-4 border-b border-[var(--sidebar-border)] flex items-center gap-3 flex-shrink-0">
        <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center text-white flex-shrink-0 shadow-sm">
          <Bot className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <h1 className="font-bold text-sm text-[var(--foreground)] tracking-tight truncate">
              {BRAND_CONFIG.appName}
            </h1>
            <span className="text-[10px] px-1.5 py-0.2 rounded-md bg-[var(--surface-input)] text-[var(--muted)] border border-[var(--border)] font-mono font-medium flex-shrink-0">
              Admin
            </span>
          </div>
          <p className="text-[11px] text-[var(--muted-soft)] font-normal truncate">Console V2</p>
        </div>

        {/* Mobile close button */}
        {onMobileClose && (
          <button
            onClick={onMobileClose}
            className="ml-auto p-1 text-[var(--muted)] hover:text-[var(--foreground)] transition-colors rounded-lg md:hidden"
            aria-label="Close navigation"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-2.5 space-y-4 overflow-y-auto">
        {navSections.map((sec) => (
          <div key={sec.title} className="space-y-0.5">
            <span className="px-2.5 text-[10px] font-semibold text-[var(--muted-soft)] uppercase tracking-wider block mb-1">
              {sec.title}
            </span>
            {sec.items.map((item) => {
              const isActive = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onMobileClose}
                  aria-current={isActive ? "page" : undefined}
                  className={`flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    isActive
                      ? "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 font-semibold border border-indigo-500/20 shadow-xs"
                      : "text-[var(--muted)] hover:text-[var(--foreground)] hover:bg-[var(--sidebar-item-hover)] border border-transparent"
                  }`}
                >
                  <Icon
                    className={`w-3.5 h-3.5 flex-shrink-0 ${
                      isActive ? "text-indigo-600 dark:text-indigo-400" : "text-[var(--muted-soft)]"
                    }`}
                  />
                  <span className="truncate">{item.name}</span>
                  {isActive && (
                    <span className="ml-auto w-1.5 h-1.5 rounded-full bg-indigo-500 flex-shrink-0" />
                  )}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      {/* Footer / Logout */}
      <div className="p-2.5 border-t border-[var(--sidebar-border)] flex-shrink-0">
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-[var(--muted)] hover:text-rose-600 dark:hover:text-rose-400 hover:bg-rose-500/10 transition-all border border-transparent hover:border-rose-500/20"
          aria-label="Sign out of admin panel"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>Sign Out</span>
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
