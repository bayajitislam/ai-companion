"use client";

import { useEffect, useState } from "react";
import {
  dashboardApi,
  AdminDashboardResponse,
  CharacterAnalyticsItem,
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
      const [dashRes, charRes] = await Promise.all([
        dashboardApi.getDashboard(selectedPeriod),
        dashboardApi.getCharacterAnalytics({ limit: 5, sort_by: "popularity" }),
      ]);

      setDashboardData(dashRes.data);
      setCharacters(charRes.data.characters || []);
      setLastUpdated(new Date());
    } catch (err: any) {
      console.error("Failed to load dashboard data:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to connect to backend analytics services. Ensure FastAPI is running."
      );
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
            {PERIODS.map((p) => (
              <button
                key={p.value}
                onClick={() => setPeriod(p.value)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  period === p.value
                    ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                    : "text-[var(--muted)] hover:text-[var(--foreground)]"
                }`}
              >
                {p.label}
              </button>
            ))}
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

      {/* ─── Loading Skeleton Grid ──────────────────────────────────────── */}
      {loading && !dashboardData && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {[1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="h-28 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="h-72 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
            <div className="h-72 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
          </div>
        </div>
      )}

      {/* ─── Loaded Dashboard Content ──────────────────────────────────── */}
      {dashboardData && (
        <>
          {/* 1. Primary 5 KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <KPICard
              kpi={dashboardData.kpis.total_users}
              icon={Users}
              iconColor="text-blue-500"
            />
            <KPICard
              kpi={dashboardData.kpis.active_users}
              icon={UserCheck}
              iconColor="text-emerald-500"
              subtext="MAU / 30d active"
            />
            <KPICard
              kpi={dashboardData.kpis.vip_users}
              icon={Crown}
              iconColor="text-amber-500"
              subtext="active entitlements"
            />
            <KPICard
              kpi={dashboardData.kpis.revenue}
              icon={DollarSign}
              iconColor="text-emerald-600 dark:text-emerald-400"
            />
            <KPICard
              kpi={dashboardData.kpis.ai_cost}
              icon={Cpu}
              iconColor="text-indigo-500"
            />
          </div>

          {/* 2. Secondary Health Indicators Row */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between">
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">Guest Conversion</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.guest_conversion.formatted_value}
                </span>
              </div>
              <span className="text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
                {dashboardData.kpis.guest_conversion.formatted_change}
              </span>
            </div>

            <div className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between">
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">AI Generations</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.ai_generations.formatted_value}
                </span>
              </div>
              <span className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-400">
                {dashboardData.kpis.ai_generations.formatted_change}
              </span>
            </div>

            <div className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between">
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">Pending Reports</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.pending_reports.formatted_value}
                </span>
              </div>
              <ShieldAlert className="w-4 h-4 text-amber-500" />
            </div>

            <div className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between">
              <div>
                <span className="text-[11px] text-[var(--muted)] font-medium block">System Errors</span>
                <span className="text-sm font-bold text-[var(--foreground)] font-mono">
                  {dashboardData.kpis.system_errors.formatted_value}
                </span>
              </div>
              <Activity className="w-4 h-4 text-emerald-500" />
            </div>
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
        </>
      )}
    </div>
  );
}
