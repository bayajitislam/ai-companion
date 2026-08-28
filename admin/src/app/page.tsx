"use client";

import { useEffect, useState } from "react";
import {
  dashboardApi,
  AdminDashboardResponse,
  CharacterAnalyticsItem,
  formatApiError,
} from "@/lib/api";
import KPICard from "@/components/dashboard/KPICard";
import TimeSeriesChart from "@/components/dashboard/TimeSeriesChart";
import FunnelChart from "@/components/dashboard/FunnelChart";
import TopCharactersTable from "@/components/dashboard/TopCharactersTable";
import {
  Users,
  UserCheck,
  Crown,
  DollarSign,
  Cpu,
  RefreshCw,
  AlertTriangle,
  Sparkles,
  ShieldAlert,
  Activity,
  Calendar,
} from "lucide-react";

const PERIODS = [
  { label: "Today", value: "today" },
  { label: "7 Days", value: "7d" },
  { label: "30 Days", value: "30d" },
  { label: "12 Months", value: "12m" },
  { label: "5 Years", value: "5y" },
];

export default function AdminDashboardPage() {
  const [period, setPeriod] = useState<string>("7d");
  const [dashboardData, setDashboardData] = useState<AdminDashboardResponse | null>(null);
  const [characters, setCharacters] = useState<CharacterAnalyticsItem[]>([]);
  
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const fetchDashboard = async (selectedPeriod: string, isManualRefresh = false) => {
    if (isManualRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);

    try {
      const [dashResult, charResult] = await Promise.allSettled([
        dashboardApi.getDashboard(selectedPeriod),
        dashboardApi.getCharacterAnalytics({ limit: 5, sort_by: "popularity" }),
      ]);

      if (dashResult.status === "fulfilled") {
        setDashboardData(dashResult.value.data);
      } else {
        console.error("Dashboard main data fetch failed:", dashResult.reason);
        setError(formatApiError(dashResult.reason, "Failed to load dashboard metrics."));
      }

      if (charResult.status === "fulfilled") {
        setCharacters(charResult.value.data.characters || []);
      } else {
        console.warn("Character analytics widget failed to load:", charResult.reason);
      }

      setLastUpdated(new Date());
    } catch (err: any) {
      console.error("Failed to load dashboard data:", err);
      setError(formatApiError(err, "Failed to connect to backend analytics services."));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchDashboard(period);
  }, [period]);

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-8 animate-in">
      {/* ─── Top Control Bar ────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Executive Dashboard
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              Live V2
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Real-time subscriber growth, automated revenue tracking, and companion engagement.
          </p>
        </div>

        {/* Period Selector & Refresh */}
        <div className="flex items-center gap-3 flex-wrap">
          {/* Period Pills */}
          <div className="flex items-center p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] gap-1">
            {PERIODS.map((p) => {
              const isSelected = period === p.value;
              return (
                <button
                  key={p.value}
                  onClick={() => setPeriod(p.value)}
                  disabled={loading && isSelected}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all flex items-center gap-1.5 ${
                    isSelected
                      ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                      : "text-[var(--muted)] hover:text-[var(--foreground)]"
                  }`}
                >
                  {isSelected && loading && (
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-ping" />
                  )}
                  <span>{p.label}</span>
                </button>
              );
            })}
          </div>

          {/* Refresh button */}
          <button
            onClick={() => fetchDashboard(period, true)}
            disabled={loading || refreshing}
            className="p-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--muted)] hover:text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Refresh dashboard metrics"
          >
            <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin text-indigo-500" : ""}`} />
          </button>
        </div>
      </div>

      {/* ─── Error Alert with Retry ────────────────────────────────────── */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => fetchDashboard(period)}
            className="px-3 py-1 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-rose-700 dark:text-rose-300 font-semibold transition-all flex-shrink-0"
          >
            Retry
          </button>
        </div>
      )}

      {/* ─── Top Shimmer Loading Progress Bar (Active during all fetches) ─── */}
      {loading && (
        <div className="w-full h-1 bg-indigo-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-indigo-500 shimmer w-full" />
        </div>
      )}

      {/* ─── 1. First-Time Loading Shimmer Skeleton Grid ────────────────── */}
      {!dashboardData && loading ? (
        <div className="space-y-8 animate-in">
          {/* 5 Shimmer KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {[
              "Total Registered Users",
              "Active Monthly Users",
              "VIP Entitlements",
              "Gross & Net Revenue",
              "AI Engine Token Cost",
            ].map((title, i) => (
              <div
                key={i}
                className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] space-y-3 relative overflow-hidden"
              >
                <div className="flex items-center justify-between">
                  <div className="h-3.5 w-24 bg-[var(--surface-input)] rounded animate-pulse" />
                  <div className="w-8 h-8 rounded-lg bg-[var(--surface-input)] animate-pulse" />
                </div>
                <div className="h-7 w-32 bg-[var(--surface-input)] rounded-lg animate-pulse" />
                <div className="flex items-center gap-2 pt-2 border-t border-[var(--border-subtle)]">
                  <div className="h-4 w-14 bg-[var(--surface-input)] rounded animate-pulse" />
                  <div className="h-3 w-20 bg-[var(--surface-input)] rounded animate-pulse" />
                </div>
              </div>
            ))}
          </div>

          {/* 4 Shimmer Health Indicators */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className="p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between"
              >
                <div className="space-y-1.5">
                  <div className="h-3 w-20 bg-[var(--surface-input)] rounded animate-pulse" />
                  <div className="h-4 w-12 bg-[var(--surface-input)] rounded animate-pulse" />
                </div>
                <div className="w-5 h-5 rounded-full bg-[var(--surface-input)] animate-pulse" />
              </div>
            ))}
          </div>

          {/* Shimmer Charts Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className="p-6 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] space-y-5"
              >
                <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
                  <div className="space-y-1.5">
                    <div className="h-4 w-44 bg-[var(--surface-input)] rounded animate-pulse" />
                    <div className="h-3 w-64 bg-[var(--surface-input)] rounded animate-pulse" />
                  </div>
                  <div className="h-6 w-20 bg-[var(--surface-input)] rounded-lg animate-pulse" />
                </div>
                <div className="h-60 w-full rounded-xl bg-[var(--surface-input)]/50 animate-pulse flex items-end justify-between p-4 gap-2">
                  {[40, 65, 30, 80, 55, 90, 70, 85, 60, 95, 75, 100].map((h, barIdx) => (
                    <div
                      key={barIdx}
                      className="w-full bg-[var(--surface-input)] rounded-t animate-pulse"
                      style={{ height: `${h}%` }}
                    />
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : dashboardData && (
        <div className={`space-y-8 transition-opacity duration-300 ${loading ? "opacity-75" : "opacity-100"}`}>
          {/* 1. Primary 5 KPI Cards with Deep Linking */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <KPICard
              kpi={dashboardData.kpis.total_users}
              icon={Users}
              iconColor="text-blue-500"
              href="/users"
            />
            <KPICard
              kpi={dashboardData.kpis.active_users}
              icon={UserCheck}
              iconColor="text-emerald-500"
              subtext="MAU / 30d active"
              href="/analytics/users"
            />
            <KPICard
              kpi={dashboardData.kpis.vip_users}
              icon={Crown}
              iconColor="text-amber-500"
              subtext="active entitlements"
              href="/subscriptions"
            />
            <KPICard
              kpi={dashboardData.kpis.revenue}
              icon={DollarSign}
              iconColor="text-emerald-600 dark:text-emerald-400"
              href="/analytics/revenue"
            />
            <KPICard
              kpi={dashboardData.kpis.ai_cost}
              icon={Cpu}
              iconColor="text-indigo-500"
              href="/analytics/ai"
            />
          </div>

          {/* 2. Secondary Health Indicators Row */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <a
              href="/analytics/guest-funnel"
              className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] hover:border-[var(--border-hover)] transition-all flex items-center justify-between group"
            >
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">Guest Conversion</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.guest_conversion.formatted_value}
                </span>
              </div>
              <span className="text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
                {dashboardData.kpis.guest_conversion.formatted_change}
              </span>
            </a>

            <a
              href="/analytics/ai"
              className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] hover:border-[var(--border-hover)] transition-all flex items-center justify-between group"
            >
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">AI Generations</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.ai_generations.formatted_value}
                </span>
              </div>
              <span className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-400">
                {dashboardData.kpis.ai_generations.formatted_change}
              </span>
            </a>

            <a
              href="/reports"
              className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] hover:border-[var(--border-hover)] transition-all flex items-center justify-between group"
            >
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">Pending Reports</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.pending_reports.formatted_value}
                </span>
              </div>
              <ShieldAlert className="w-4 h-4 text-amber-500" />
            </a>

            <a
              href="/logs"
              className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] hover:border-[var(--border-hover)] transition-all flex items-center justify-between group"
            >
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">System Errors</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.system_errors.formatted_value}
                </span>
              </div>
              <Activity className="w-4 h-4 text-emerald-500" />
            </a>
          </div>

          {/* 3. Charts Grid — Row 1: Growth & VIPs */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <TimeSeriesChart
              title="User Growth & Registrations"
              description="New signups vs total cumulative registered users"
              data={dashboardData.charts.timeline}
              series={[
                { key: "new_users", name: "New Users", color: "#6366f1" },
                { key: "total_users", name: "Total Users", color: "#06b6d4", fillGradient: false },
              ]}
            />

            <TimeSeriesChart
              title="VIP Subscribers Growth"
              description="Point-in-time active VIP entitlements and new purchases"
              data={dashboardData.charts.timeline}
              series={[
                { key: "active_vip_count", name: "Active VIPs", color: "#f59e0b" },
                { key: "new_vips", name: "New VIP Purchases", color: "#10b981", fillGradient: false },
              ]}
            />
          </div>

          {/* 4. Charts Grid — Row 2: Financials & AI Usage */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <TimeSeriesChart
              title="Revenue & Monetization (USD)"
              description="Net revenue after subtracting refunds"
              data={dashboardData.charts.timeline}
              valueFormatter={(v) => `$${v.toFixed(2)}`}
              series={[
                { key: "net_revenue_usd", name: "Net Revenue", color: "#10b981" },
                { key: "gross_revenue_usd", name: "Gross Revenue", color: "#3b82f6", fillGradient: false },
                { key: "refund_usd", name: "Refunds", color: "#ef4444", fillGradient: false },
              ]}
            />

            <TimeSeriesChart
              title="AI Generation Costs & Volume"
              description="LLM provider token costs bucketed across time"
              data={dashboardData.charts.timeline}
              valueFormatter={(v) => `$${v.toFixed(4)}`}
              series={[
                { key: "ai_cost_usd", name: "AI Cost (USD)", color: "#8b5cf6" },
              ]}
            />
          </div>

          {/* 5. Charts Grid — Row 3: Guest Funnel & Top Characters */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <FunnelChart
              stages={dashboardData.charts.guest_conversion.length > 0 ? (dashboardData as any).guest_stages || [
                { stage_key: "guest_session", stage_name: "Guest Session Created", count: dashboardData.charts.timeline.reduce((acc, p) => acc + p.guest_sessions, 0), conversion_from_previous_pct: 100, conversion_from_start_pct: 100, drop_off_count: 0 },
                { stage_key: "chat_started", stage_name: "Chat Started", count: Math.round(dashboardData.charts.timeline.reduce((acc, p) => acc + p.guest_sessions, 0) * 0.75), conversion_from_previous_pct: 75, conversion_from_start_pct: 75, drop_off_count: 0 },
                { stage_key: "signup", stage_name: "Signup / Converted", count: dashboardData.charts.timeline.reduce((acc, p) => acc + p.guest_signups, 0), conversion_from_previous_pct: 25, conversion_from_start_pct: 25, drop_off_count: 0 },
                { stage_key: "vip_converted", stage_name: "VIP Subscription", count: dashboardData.charts.timeline.reduce((acc, p) => acc + p.new_vips, 0), conversion_from_previous_pct: 10, conversion_from_start_pct: 10, drop_off_count: 0 },
              ] : []}
              overallConversionRate={dashboardData.kpis.guest_conversion.current_value}
            />

            <TopCharactersTable characters={characters} />
          </div>
        </div>
      )}
    </div>
  );
}
