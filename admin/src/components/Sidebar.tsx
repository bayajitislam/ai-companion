"use client";

import { useState, useEffect, useRef } from "react";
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
  MessageSquareText,
  Bell,
  X,
  CreditCard,
  Crown,
  TrendingUp,
  DollarSign,
  Cpu,
  Filter,
  BarChart3,
  Megaphone,
  Home,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronRight,
  Shield,
  User as UserIcon,
} from "lucide-react";

interface AdminProfile {
  id?: string;
  email?: string;
  full_name?: string | null;
  is_superuser?: boolean;
}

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
      { name: "AI Chat Studio", href: "/chat", icon: MessageSquareText },
      { name: "Home Feed", href: "/home-feed", icon: Home },
      { name: "Promo Banners", href: "/banners", icon: Megaphone },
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
    title: "OPERATIONS",
    items: [
      { name: "Notifications", href: "/notifications", icon: Bell },
      { name: "Audit & Error Logs", href: "/logs", icon: ShieldCheck },
    ],
  },
  {
    title: "SYSTEM",
    items: [
      { name: "Configuration", href: "/config", icon: Settings },
    ],
  },
];

interface SidebarProps {
  mobileOpen?: boolean;
  onMobileClose?: () => void;
}

export default function Sidebar({ mobileOpen = false, onMobileClose }: SidebarProps) {
  const pathname = usePathname();
  const [adminUser, setAdminUser] = useState<AdminProfile | null>(null);
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const profileMenuRef = useRef<HTMLDivElement>(null);

  // Load user profile & saved collapsed preference from localStorage
  useEffect(() => {
    try {
      const storedUser = localStorage.getItem("admin_user");
      if (storedUser) {
        setAdminUser(JSON.parse(storedUser));
      }
      const storedCollapsed = localStorage.getItem("admin_sidebar_collapsed");
      if (storedCollapsed === "true") {
        setIsCollapsed(true);
      }
    } catch {
      // ignore parse errors
    }
  }, []);

  // Close profile dropdown menu on click outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (profileMenuRef.current && !profileMenuRef.current.contains(event.target as Node)) {
        setShowProfileMenu(false);
      }
    };
    if (showProfileMenu) {
      document.addEventListener("mousedown", handleClickOutside);
    }
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [showProfileMenu]);

  const toggleCollapse = () => {
    setIsCollapsed((prev) => {
      const next = !prev;
      localStorage.setItem("admin_sidebar_collapsed", next.toString());
      return next;
    });
  };

  const handleLogout = () => {
    localStorage.removeItem("admin_token");
    localStorage.removeItem("admin_user");
    window.location.href = "/login";
  };

  const displayName = adminUser?.full_name || adminUser?.email?.split("@")[0] || "Super Admin";
  const displayEmail = adminUser?.email || "admin@lashara.com";
  const avatarInitial = displayName.charAt(0).toUpperCase() || "A";

  const sidebarContent = (
    <aside
      className={`bg-[var(--sidebar-bg)] text-[var(--foreground)] border-r border-[var(--sidebar-border)] flex flex-col h-full flex-shrink-0 select-none transition-all duration-200 relative ${
        isCollapsed ? "w-[72px]" : "w-64"
      }`}
      aria-label="Admin navigation"
    >
      {/* ─── Brand Header & Collapse Toggle ─── */}
      <div className={`p-4 border-b border-[var(--sidebar-border)] flex items-center flex-shrink-0 ${
        isCollapsed ? "justify-center" : "justify-between gap-3"
      }`}>
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center text-white flex-shrink-0 shadow-sm shadow-indigo-500/20">
            <Bot className="w-4 h-4" />
          </div>
          {!isCollapsed && (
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
          )}
        </div>

        {/* Desktop Collapse / Expand Toggle Button */}
        <button
          onClick={toggleCollapse}
          title={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          className={`p-1.5 rounded-lg text-[var(--muted)] hover:text-[var(--foreground)] hover:bg-[var(--surface-input)] transition-all hidden md:flex items-center justify-center border border-transparent hover:border-[var(--border)] ${
            isCollapsed ? "mt-2" : ""
          }`}
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? (
            <PanelLeftOpen className="w-4 h-4 text-indigo-500" />
          ) : (
            <PanelLeftClose className="w-4 h-4" />
          )}
        </button>

        {/* Mobile close button */}
        {onMobileClose && (
          <button
            onClick={onMobileClose}
            className="p-1 text-[var(--muted)] hover:text-[var(--foreground)] transition-colors rounded-lg md:hidden ml-auto"
            aria-label="Close navigation"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* ─── Navigation List ─── */}
      <nav className="flex-1 p-2 space-y-4 overflow-y-auto overflow-x-hidden">
        {navSections.map((sec) => (
          <div key={sec.title} className="space-y-1">
            {!isCollapsed ? (
              <span className="px-2.5 text-[10px] font-semibold text-[var(--muted-soft)] uppercase tracking-wider block mb-1">
                {sec.title}
              </span>
            ) : (
              <div className="w-6 h-[1px] bg-[var(--border)] mx-auto my-2 opacity-50" />
            )}
            {sec.items.map((item) => {
              const isActive = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onMobileClose}
                  title={isCollapsed ? item.name : undefined}
                  aria-current={isActive ? "page" : undefined}
                  className={`flex items-center rounded-xl text-xs font-medium transition-all group ${
                    isCollapsed
                      ? "justify-center p-2.5 w-10 h-10 mx-auto"
                      : "gap-2.5 px-3 py-2"
                  } ${
                    isActive
                      ? "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 font-semibold border border-indigo-500/25 shadow-xs"
                      : "text-[var(--muted)] hover:text-[var(--foreground)] hover:bg-[var(--sidebar-item-hover)] border border-transparent"
                  }`}
                >
                  <Icon
                    className={`w-4 h-4 flex-shrink-0 transition-transform group-hover:scale-110 ${
                      isActive ? "text-indigo-600 dark:text-indigo-400" : "text-[var(--muted-soft)]"
                    }`}
                  />
                  {!isCollapsed && (
                    <>
                      <span className="truncate">{item.name}</span>
                      {isActive && (
                        <span className="ml-auto w-1.5 h-1.5 rounded-full bg-indigo-500 flex-shrink-0" />
                      )}
                    </>
                  )}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      {/* ─── Bottom Profile Section (Avatar Only + Click Popover Menu) ─── */}
      <div
        ref={profileMenuRef}
        className="p-3 border-t border-[var(--sidebar-border)] bg-[var(--surface)] flex-shrink-0 relative flex justify-center items-center"
      >
        {/* Floating Profile Details Popover Dropdown Card */}
        {showProfileMenu && (
          <div
            className="absolute bottom-16 left-3 w-72 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] p-4 shadow-2xl z-50 animate-in space-y-3"
            style={{
              boxShadow: "0 20px 40px -10px rgba(0,0,0,0.5), 0 0 0 1px rgba(255,255,255,0.05)",
            }}
          >
            {/* Popover Header */}
            <div className="flex items-center gap-3 pb-3 border-b border-[var(--border)]">
              <div className="relative flex-shrink-0">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-500 via-purple-500 to-pink-500 text-white font-bold text-sm flex items-center justify-center shadow-md">
                  {avatarInitial}
                </div>
                <span className="absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full bg-emerald-500 border-2 border-[var(--surface-elevated)]" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-1.5">
                  <h4 className="font-bold text-xs text-[var(--foreground)] truncate">
                    {displayName}
                  </h4>
                  <span className="px-1.5 py-0.2 rounded-md text-[9px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 font-mono shrink-0">
                    Online
                  </span>
                </div>
                <p className="text-[11px] text-[var(--muted)] truncate font-mono mt-0.5">
                  {displayEmail}
                </p>
              </div>
            </div>

            {/* Account Details & Role */}
            <div className="space-y-1 text-xs">
              <div className="flex items-center justify-between p-2 rounded-lg bg-[var(--surface-input)] text-[11px]">
                <span className="text-[var(--muted)]">Admin Privilege</span>
                <span className="font-semibold text-indigo-500 flex items-center gap-1">
                  <Shield className="w-3 h-3" />
                  Superuser
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-[var(--surface-input)] text-[11px]">
                <span className="text-[var(--muted)]">Security Session</span>
                <span className="font-mono text-emerald-500">256-Bit TLS</span>
              </div>
            </div>

            {/* Logout CTA Button */}
            <button
              onClick={handleLogout}
              className="w-full flex items-center justify-center gap-2 p-2.5 rounded-xl text-xs font-semibold text-rose-500 hover:text-white bg-rose-500/10 hover:bg-rose-600 transition-all border border-rose-500/20 shadow-xs"
            >
              <LogOut className="w-4 h-4" />
              <span>Sign Out of Console</span>
            </button>
          </div>
        )}

        {/* Profile Avatar Button (Click to toggle profile info) */}
        <button
          onClick={() => setShowProfileMenu((prev) => !prev)}
          title={`Signed in as ${displayName} (${displayEmail}) - Click for details`}
          className={`group flex items-center gap-2.5 p-1.5 rounded-xl transition-all border ${
            showProfileMenu
              ? "bg-indigo-500/15 border-indigo-500/40 shadow-sm"
              : "hover:bg-[var(--surface-elevated)] border-transparent hover:border-[var(--border)]"
          } ${isCollapsed ? "w-10 h-10 justify-center p-0" : "w-full"}`}
        >
          {/* Avatar circle with status dot */}
          <div className="relative flex-shrink-0">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-indigo-500 via-purple-500 to-pink-500 text-white font-bold text-xs flex items-center justify-center shadow-xs group-hover:scale-105 transition-transform">
              {avatarInitial}
            </div>
            <span className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-emerald-500 border-2 border-[var(--surface-elevated)]" />
          </div>

          {/* User Name & Chevron (Expanded Mode Only) */}
          {!isCollapsed && (
            <div className="min-w-0 flex-1 text-left flex items-center justify-between">
              <div className="min-w-0">
                <p className="font-bold text-xs text-[var(--foreground)] truncate">
                  {displayName}
                </p>
                <p className="text-[10px] text-[var(--muted-soft)] font-mono truncate">
                  {displayEmail}
                </p>
              </div>
              <ChevronRight
                className={`w-3.5 h-3.5 text-[var(--muted)] transition-transform ${
                  showProfileMenu ? "rotate-90 text-indigo-500" : "group-hover:translate-x-0.5"
                }`}
              />
            </div>
          )}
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
