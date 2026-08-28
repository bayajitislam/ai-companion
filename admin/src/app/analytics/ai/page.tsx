"use client";

import { useEffect, useState } from "react";
import { dashboardApi, AdminAIAnalyticsResponse } from "@/lib/api";
import TimeSeriesChart from "@/components/dashboard/TimeSeriesChart";
import {
  Cpu,
  Zap,
  DollarSign,
  TrendingUp,
  RefreshCw,
  Download,
  AlertTriangle,
  Crown,
  Users,
} from "lucide-react";

const RANGES = [
  { label: "Today", value: "today" },
  { label: "7 Days", value: "7d" },
  { label: "30 Days", value: "30d" },
  { label: "12 Months", value: "12m" },
  { label: "5 Years", value: "5y" },
];

export default function AIAnalyticsPage() {
  const [range, setRange] = useState<string>("7d");
  const [aiData, setAIData] = useState<AdminAIAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAIData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await dashboardApi.getAIAnalytics(range);
      setAIData(res.data);
    } catch (err: any) {
      console.error("Failed to load AI analytics:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to load AI inference analytics."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAIData();
  }, [range]);

  const exportCSV = () => {
    if (!aiData || !aiData.trends || aiData.trends.length === 0) return;
    const headers = ["Date Label", "Generations", "Input Tokens", "Output Tokens", "Total Tokens", "Cost USD", "Failed Generations"];
    const rows = aiData.trends.map((t) => [
      `"${t.date_label}"`,
      t.generations,
      t.input_tokens,
      t.output_tokens,
      t.total_tokens,
      t.cost_usd,
      t.failed_generations,
    ]);
    const csvContent = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `ai_usage_analytics_${range}_${new Date().toISOString().slice(0, 10)}.csv`);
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
              AI Inference & Token Analytics
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              LLM Telemetry
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Real-time token utilization, cost per generation, provider breakdowns, and top spenders.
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
            disabled={loading || !aiData?.trends?.length}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Export CSV"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Export CSV</span>
          </button>

          <button
            onClick={fetchAIData}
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
      {loading && !aiData ? (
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
          {aiData && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Total AI Generations</span>
                  <Cpu className="w-4 h-4 text-indigo-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {aiData.total_generations.toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  {aiData.failed_generations_count} failed (
                  {aiData.total_generations > 0
                    ? ((aiData.failed_generations_count / aiData.total_generations) * 100).toFixed(2)
                    : "0.00"}
                  %)
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Total Tokens Used</span>
                  <Zap className="w-4 h-4 text-amber-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  {aiData.total_tokens.toLocaleString()}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  {aiData.input_tokens.toLocaleString()} in / {aiData.output_tokens.toLocaleString()} out
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Estimated AI Cost</span>
                  <DollarSign className="w-4 h-4 text-emerald-500" />
                </div>
                <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 font-mono">
                  ${aiData.estimated_cost_usd.toFixed(4)}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Provider API inference expense
                </span>
              </div>

              <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium text-[var(--muted)]">Cost Per Generation</span>
                  <TrendingUp className="w-4 h-4 text-purple-500" />
                </div>
                <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                  ${aiData.avg_cost_per_generation_usd.toFixed(5)}
                </div>
                <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                  Average across all tiers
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
              <button onClick={fetchAIData} className="underline font-semibold">Retry</button>
            </div>
          )}

          {/* ─── Charts & Breakdowns ──────────────────────────────────── */}
          {aiData && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <TimeSeriesChart
                  title="AI Generation Volume & Activity"
                  description="Message generation requests processed over time"
                  data={aiData.trends}
                  series={[
                    { key: "generations", name: "Generations", color: "#6366f1" },
                    { key: "failed_generations", name: "Failed", color: "#ef4444", fillGradient: false },
                  ]}
                />

                <TimeSeriesChart
                  title="Inference Cost Over Time (USD)"
                  description="Token cost progression for LLM inference"
                  data={aiData.trends}
                  valueFormatter={(v) => `$${v.toFixed(4)}`}
                  series={[
                    { key: "cost_usd", name: "Cost (USD)", color: "#8b5cf6" },
                  ]}
                />
              </div>

              {/* Provider & Model Breakdowns */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Provider Breakdown */}
                <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                  <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">Provider Breakdown</h4>
                  <p className="text-xs text-[var(--muted)] mb-4">Inference volume by LLM provider</p>
                  <div className="space-y-3">
                    {aiData.provider_breakdown.map((p) => (
                      <div key={p.provider} className="space-y-1">
                        <div className="flex justify-between text-xs font-medium">
                          <span className="text-[var(--foreground)] uppercase font-mono">{p.provider}</span>
                          <span className="font-mono text-[var(--muted)]">
                            {p.generations.toLocaleString()} ({p.percentage.toFixed(1)}%) — ${p.cost_usd.toFixed(4)}
                          </span>
                        </div>
                        <div className="h-2 w-full rounded-full bg-[var(--surface-input)] overflow-hidden">
                          <div
                            className="h-full rounded-full bg-indigo-600"
                            style={{ width: `${Math.min(100, Math.max(5, p.percentage))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Model Breakdown */}
                <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                  <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">Model Distribution</h4>
                  <p className="text-xs text-[var(--muted)] mb-4">Active model usage share</p>
                  <div className="space-y-3">
                    {aiData.model_breakdown.map((m) => (
                      <div key={m.model_name} className="space-y-1">
                        <div className="flex justify-between text-xs font-medium">
                          <span className="text-[var(--foreground)] font-mono">{m.model_name}</span>
                          <span className="font-mono text-[var(--muted)]">
                            {m.generations.toLocaleString()} ({m.percentage.toFixed(1)}%) — ${m.cost_usd.toFixed(4)}
                          </span>
                        </div>
                        <div className="h-2 w-full rounded-full bg-[var(--surface-input)] overflow-hidden">
                          <div
                            className="h-full rounded-full bg-purple-600"
                            style={{ width: `${Math.min(100, Math.max(5, m.percentage))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* User Tier Breakdown & Top Users Table */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Tier Breakdown */}
                <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                  <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">Spend by User Tier</h4>
                  <p className="text-xs text-[var(--muted)] mb-4">VIP vs Free vs Guest inference utilization</p>
                  <div className="space-y-4">
                    {aiData.tier_breakdown.map((t) => (
                      <div key={t.tier} className="p-3 rounded-lg bg-[var(--surface-input)] border border-[var(--border-subtle)] flex items-center justify-between">
                        <div>
                          <div className="flex items-center gap-1.5 font-bold text-xs text-[var(--foreground)]">
                            {t.tier === "VIP" ? <Crown className="w-3.5 h-3.5 text-amber-500" /> : <Users className="w-3.5 h-3.5 text-blue-500" />}
                            <span>{t.tier} Tier</span>
                          </div>
                          <span className="text-[11px] text-[var(--muted)] font-mono mt-0.5 block">
                            {t.generations.toLocaleString()} replies • {t.total_tokens.toLocaleString()} tokens
                          </span>
                        </div>
                        <div className="text-right">
                          <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400 text-xs block">
                            ${t.cost_usd.toFixed(4)}
                          </span>
                          <span className="text-[10px] text-[var(--muted-soft)] font-mono">
                            ${t.avg_cost_per_generation_usd.toFixed(5)}/req
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Top Users by Spend */}
                <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                  <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">Top Consumers by AI Spend</h4>
                  <p className="text-xs text-[var(--muted)] mb-4">Highest token and compute users</p>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-[var(--border)] text-[var(--muted)] font-medium">
                          <th className="pb-2">User</th>
                          <th className="pb-2">Tier</th>
                          <th className="pb-2 text-right">Tokens</th>
                          <th className="pb-2 text-right">Cost (USD)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--border-subtle)]">
                        {aiData.top_users.map((u) => (
                          <tr key={u.user_id}>
                            <td className="py-2 font-mono text-[var(--foreground)] truncate max-w-[140px]">
                              {u.email || (u.user_id ? u.user_id.slice(0, 8) : "Anonymous")}
                            </td>
                            <td className="py-2">
                              <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${u.is_premium ? "bg-amber-500/10 text-amber-500" : "bg-zinc-500/10 text-zinc-400"}`}>
                                {u.is_premium ? "VIP" : "Free"}
                              </span>
                            </td>
                            <td className="py-2 text-right font-mono text-[var(--muted)]">
                              {u.total_tokens.toLocaleString()}
                            </td>
                            <td className="py-2 text-right font-mono font-bold text-emerald-600 dark:text-emerald-400">
                              ${u.cost_usd.toFixed(4)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
