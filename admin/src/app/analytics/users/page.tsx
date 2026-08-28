"use client";

import { useEffect, useState } from "react";
import { analyticsApi, AnalyticsTrendsResponse } from "@/lib/api";
import TimeSeriesChart from "@/components/dashboard/TimeSeriesChart";
import {
  Users,
  UserCheck,
  Crown,
  TrendingUp,
  RefreshCw,
  Download,
  AlertTriangle,
  Activity,
} from "lucide-react";

const RANGES = [
  { label: "Today", value: "today" },
  { label: "7 Days", value: "7d" },
  { label: "30 Days", value: "30d" },
  { label: "12 Months", value: "12m" },
  { label: "5 Years", value: "5y" },
];

export default function UsersAnalyticsPage() {
  const [range, setRange] = useState<string>("7d");
  const [trends, setTrends] = useState<AnalyticsTrendsResponse | null>(null);
  const [sysData, setSysData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchUserData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [trendRes, sysRes] = await Promise.all([
        analyticsApi.getTrends(range),
        analyticsApi.getSystemAnalytics(),
      ]);
      setTrends(trendRes.data);
      setSysData(sysRes.data);
    } catch (err: any) {
      console.error("Failed to load user analytics:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to load user analytics from backend."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUserData();
  }, [range]);

  const exportCSV = () => {
    if (!trends || !trends.points || trends.points.length === 0) return;
    const headers = ["Date Label", "Total Users", "Free Users", "Premium VIP Users", "Guest Sessions", "Conversions"];
    const rows = trends.points.map((p) => [
      `"${p.date_label}"`,
      p.total_users,
      p.free_users,
      p.premium_users,
      p.guest_sessions,
      p.conversions,
    ]);
    const csvContent = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `user_growth_analytics_${range}_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Header ───────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Users & Growth Analytics
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              DAU / WAU / MAU
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Audited user acquisition rates, retention cohorts, active engagement, and cohort growth.
          </p>
        </div>

        {/* Range Selector & Actions */}
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] gap-1">
            {RANGES.map((r) => {
              const isSelected = range === r.value;
              return (
                <button
                  key={r.value}
                  onClick={() => setRange(r.value)}
                  className={`relative flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    isSelected
                      ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                      : "text-[var(--muted)] hover:text-[var(--foreground)]"
                  }`}
                >
                  {isSelected && loading && (
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-ping" />
                  )}
                  {r.label}
                </button>
              );
            })}
          </div>

          <button
            onClick={exportCSV}
            disabled={loading || !trends?.points?.length}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Export CSV"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Export CSV</span>
          </button>

          <button
            onClick={fetchUserData}
            disabled={loading}
            className="p-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--muted)] hover:text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-500" : ""}`} />
          </button>
        </div>
      </div>

      {/* ─── Top Shimmer Loading Progress Bar ─────────────────────────── */}
      {loading && (
        <div className="w-full h-1 bg-indigo-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-indigo-500 shimmer w-full" />
        </div>
      )}

      {/* ─── First-Time Loading Skeleton ─────────────────────────────── */}
      {loading && !sysData && !trends ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {[1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] h-24 animate-pulse" />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="h-72 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
            <div className="h-72 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
          </div>
        </div>
      ) : (
        <div className={`space-y-6 transition-opacity duration-300 ${loading ? "opacity-75" : "opacity-100"}`}>
          {/* ─── Metric Cards ─────────────────────────────────────────── */}
          {sysData && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Total Registered</span>
                  <Users className="w-4 h-4 text-blue-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {sysData.total_users?.toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Cumulative accounts
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">DAU (24h Active)</span>
                  <Activity className="w-4 h-4 text-emerald-500" />
                </div>
                <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 font-mono">
                  {sysData.dau?.toLocaleString() || 0}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Daily active chatters
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">WAU (7d Active)</span>
                  <UserCheck className="w-4 h-4 text-indigo-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {sysData.wau?.toLocaleString() || 0}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Weekly active users
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">MAU (30d Active)</span>
                  <TrendingUp className="w-4 h-4 text-purple-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {sysData.mau?.toLocaleString() || 0}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Monthly active users
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">VIP Subscribers</span>
                  <Crown className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-2xl font-bold text-amber-600 dark:text-amber-400 font-mono">
                  {sysData.active_premium_users_count?.toLocaleString() || 0}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Active VIP entitlements
                </span>
              </div>
            </div>
          )}

          {/* ─── Error Alert ──────────────────────────────────────────── */}
          {error && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
              <button onClick={fetchUserData} className="underline font-semibold">Retry</button>
            </div>
          )}

          {/* ─── Charts ───────────────────────────────────────────────── */}
          {trends && trends.points && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <TimeSeriesChart
                  title="User Growth & Cumulative Registrations"
                  description="Trajectory of total registered user accounts over time"
                  data={trends.points}
                  series={[
                    { key: "total_users", name: "Total Users", color: "#6366f1" },
                    { key: "free_users", name: "Free Tier Users", color: "#06b6d4", fillGradient: false },
                  ]}
                />

                <TimeSeriesChart
                  title="VIP vs Free Distribution"
                  description="Paid VIP subscribers vs free tier users in this range"
                  data={trends.points}
                  series={[
                    { key: "premium_users", name: "VIP Subscribers", color: "#f59e0b" },
                    { key: "conversions", name: "Signups / Conversions", color: "#10b981", fillGradient: false },
                  ]}
                />
              </div>

              <div className="grid grid-cols-1 gap-6">
                <TimeSeriesChart
                  title="Guest Trial Sessions & Pipeline"
                  description="Anonymous guest trial user volume and conversion points"
                  data={trends.points}
                  series={[
                    { key: "guest_sessions", name: "Guest Sessions", color: "#8b5cf6" },
                    { key: "conversions", name: "Account Conversions", color: "#10b981", fillGradient: false },
                  ]}
                />
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
