"use client";

import { useEffect, useState } from "react";
import { analyticsApi, paymentApi, AdminPaymentSummaryResponse } from "@/lib/api";
import TimeSeriesChart from "@/components/dashboard/TimeSeriesChart";
import {
  DollarSign,
  CreditCard,
  RotateCcw,
  RefreshCw,
  Download,
  AlertTriangle,
  Crown,
} from "lucide-react";

const RANGES = [
  { label: "Today", value: "today" },
  { label: "7 Days", value: "7d" },
  { label: "30 Days", value: "30d" },
  { label: "12 Months", value: "12m" },
  { label: "5 Years", value: "5y" },
];

export default function RevenueAnalyticsPage() {
  const [range, setRange] = useState<string>("7d");
  const [payTrends, setPayTrends] = useState<any[]>([]);
  const [summary, setSummary] = useState<AdminPaymentSummaryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchRevenueData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [trendRes, summaryRes] = await Promise.all([
        analyticsApi.getPaymentTrends(range, "ALL"),
        paymentApi.getSummary("ALL"),
      ]);
      setPayTrends(trendRes.data.points || []);
      setSummary(summaryRes.data);
    } catch (err: any) {
      console.error("Failed to load revenue analytics:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to load revenue trends."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRevenueData();
  }, [range]);

  const exportCSV = () => {
    if (!payTrends || payTrends.length === 0) return;
    const headers = ["Date Label", "Gross Revenue (USD)", "Refunds (USD)", "Net Revenue (USD)", "Transactions Count", "New Subscriptions"];
    const rows = payTrends.map((p) => [
      `"${p.date_label}"`,
      p.gross_revenue_usd,
      p.refunds_usd,
      p.net_revenue_usd,
      p.transaction_count,
      p.new_subscriptions_count,
    ]);
    const csvContent = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `revenue_trends_${range}_${new Date().toISOString().slice(0, 10)}.csv`);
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
              Revenue & Monetization Analytics
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 font-mono">
              Audited Financials
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Gross revenue velocity, subscription renewals, chargebacks/refunds, and plan distributions.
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
            disabled={loading || !payTrends.length}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Export CSV"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Export CSV</span>
          </button>

          <button
            onClick={fetchRevenueData}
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
          <div className="h-full bg-gradient-to-r from-emerald-500 via-teal-400 to-emerald-500 shimmer w-full" />
        </div>
      )}

      {/* ─── First-Time Loading Skeleton ─────────────────────────────── */}
      {loading && !summary && payTrends.length === 0 ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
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
          {summary && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Net Revenue</span>
                  <DollarSign className="w-4 h-4 text-emerald-500" />
                </div>
                <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 font-mono">
                  ${summary.net_revenue_usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  After deducting refunds
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Gross Revenue</span>
                  <CreditCard className="w-4 h-4 text-blue-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  ${summary.gross_revenue_usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  {summary.total_transactions} total transactions
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Refunds Granted</span>
                  <RotateCcw className="w-4 h-4 text-rose-500" />
                </div>
                <div className="text-2xl font-bold text-rose-600 dark:text-rose-400 font-mono">
                  ${summary.refunds_usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  {summary.refund_count} refunds processed
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">VIP Plan Ratio</span>
                  <Crown className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {summary.monthly_subscriptions_count} / {summary.yearly_subscriptions_count}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Monthly vs Yearly active plans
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
              <button onClick={fetchRevenueData} className="underline font-semibold">Retry</button>
            </div>
          )}

          {/* ─── Charts ───────────────────────────────────────────────── */}
          {payTrends && payTrends.length > 0 && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <TimeSeriesChart
                  title="Revenue Velocity & Financial Streams"
                  description="Net revenue stream compared against gross inflow and refunds"
                  data={payTrends}
                  valueFormatter={(v) => `$${v.toFixed(2)}`}
                  series={[
                    { key: "net_revenue_usd", name: "Net Revenue", color: "#10b981" },
                    { key: "gross_revenue_usd", name: "Gross Revenue", color: "#3b82f6", fillGradient: false },
                    { key: "refunds_usd", name: "Refunds", color: "#ef4444", fillGradient: false },
                  ]}
                />

                <TimeSeriesChart
                  title="Transaction Volume & VIP Conversions"
                  description="Purchases and lifecycle transactions over time"
                  data={payTrends}
                  series={[
                    { key: "transaction_count", name: "Transactions", color: "#6366f1" },
                    { key: "new_subscriptions_count", name: "New VIP Subscriptions", color: "#f59e0b", fillGradient: false },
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
