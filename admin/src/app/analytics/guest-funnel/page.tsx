"use client";

import { useEffect, useState } from "react";
import { dashboardApi, AdminGuestFunnelResponse } from "@/lib/api";
import FunnelChart from "@/components/dashboard/FunnelChart";
import TimeSeriesChart from "@/components/dashboard/TimeSeriesChart";
import {
  UserCheck,
  MessageSquare,
  UserPlus,
  Crown,
  TrendingUp,
  RefreshCw,
  Download,
  AlertTriangle,
  RotateCcw,
} from "lucide-react";

const RANGES = [
  { label: "Today", value: "today" },
  { label: "7 Days", value: "7d" },
  { label: "30 Days", value: "30d" },
  { label: "12 Months", value: "12m" },
  { label: "5 Years", value: "5y" },
];

export default function GuestFunnelAnalyticsPage() {
  const [range, setRange] = useState<string>("7d");
  const [funnelData, setFunnelData] = useState<AdminGuestFunnelResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchFunnel = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await dashboardApi.getGuestFunnel(range);
      setFunnelData(res.data);
    } catch (err: any) {
      console.error("Failed to load guest funnel:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to load guest conversion funnel."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFunnel();
  }, [range]);

  const exportCSV = () => {
    if (!funnelData || !funnelData.trends || funnelData.trends.length === 0) return;
    const headers = ["Date Label", "Sessions Created", "Chats Started", "Gates Shown", "Signups", "Returning Logins", "VIP Conversions", "Conversion Rate %"];
    const rows = funnelData.trends.map((t) => [
      `"${t.date_label}"`,
      t.sessions_created,
      t.chats_started,
      t.gates_shown,
      t.signups,
      t.returning_logins ?? 0,
      t.vip_conversions,
      t.conversion_rate_pct,
    ]);
    const csvContent = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `guest_funnel_analytics_${range}_${new Date().toISOString().slice(0, 10)}.csv`);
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
              Guest Conversion Pipeline
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 font-mono">
              Acquisition Funnel
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Real tracked conversion pipeline from anonymous guest trial session through VIP subscription.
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
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-ping" />
                  )}
                  {r.label}
                </button>
              );
            })}
          </div>

          <button
            onClick={exportCSV}
            disabled={loading || !funnelData?.trends?.length}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Export CSV"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Export CSV</span>
          </button>

          <button
            onClick={fetchFunnel}
            disabled={loading}
            className="p-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--muted)] hover:text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-emerald-500" : ""}`} />
          </button>
        </div>
      </div>

      {/* ─── Top Shimmer Loading Progress Bar ─────────────────────────── */}
      {loading && (
        <div className="w-full h-1 bg-emerald-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-emerald-500 via-cyan-400 to-emerald-500 shimmer w-full" />
        </div>
      )}

      {/* ─── First-Time Loading Skeleton ─────────────────────────────── */}
      {loading && !funnelData ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
            {[1, 2, 3, 4, 5, 6].map((i) => (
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
          {funnelData && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Guest Sessions</span>
                  <UserCheck className="w-4 h-4 text-blue-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {funnelData.total_guest_sessions.toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Anonymous visitors
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Chats Started</span>
                  <MessageSquare className="w-4 h-4 text-indigo-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {funnelData.total_chats_started.toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Sent 1+ guest reply
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">New Signups</span>
                  <UserPlus className="w-4 h-4 text-cyan-500" />
                </div>
                <div className="text-2xl font-bold text-cyan-600 dark:text-cyan-400 font-mono">
                  {funnelData.total_signups.toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  First-time accounts
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Returning Logins</span>
                  <RotateCcw className="w-4 h-4 text-purple-500" />
                </div>
                <div className="text-2xl font-bold text-purple-600 dark:text-purple-400 font-mono">
                  {(funnelData.total_returning_logins ?? 0).toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Re-authenticated
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">VIP Conversions</span>
                  <Crown className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-2xl font-bold text-amber-600 dark:text-amber-400 font-mono">
                  {funnelData.total_vip_conversions.toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Subscribed to VIP
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Conversion Rate</span>
                  <TrendingUp className="w-4 h-4 text-emerald-500" />
                </div>
                <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 font-mono">
                  {funnelData.overall_conversion_rate_pct.toFixed(1)}%
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Guest to New Account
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
              <button onClick={fetchFunnel} className="underline font-semibold">Retry</button>
            </div>
          )}

          {/* ─── Funnel & Timeseries ──────────────────────────────────── */}
          {funnelData && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <FunnelChart
                  stages={funnelData.stages}
                  overallConversionRate={funnelData.overall_conversion_rate_pct}
                />

                <TimeSeriesChart
                  title="Pipeline Volume Trends"
                  description="Guest trial events and user re-authentications across the selected time period"
                  data={funnelData.trends}
                  series={[
                    { key: "sessions_created", name: "Sessions", color: "#6366f1" },
                    { key: "chats_started", name: "Chats Started", color: "#06b6d4", fillGradient: false },
                    { key: "signups", name: "New Signups", color: "#10b981", fillGradient: false },
                    { key: "returning_logins", name: "Returning Logins", color: "#a855f7", fillGradient: false },
                    { key: "vip_conversions", name: "VIP", color: "#f59e0b", fillGradient: false },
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
