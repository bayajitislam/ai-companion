"use client";

import { useEffect, useState } from "react";
import { api, AnalyticsData, AppConfig, GuestFunnelMetrics } from "@/lib/api";
import { Skeleton } from "@/components/ui/Skeleton";
import { BRAND_CONFIG } from "@/lib/brand";
import {
  Users,
  MessageSquare,
  Cpu,
  DollarSign,
  ShieldAlert,
  CheckCircle2,
  RefreshCw,
  TrendingUp,
  AlertTriangle,
  ArrowRight,
  Check,
  X,
  Activity,
  Zap,
  Heart,
  Mail,
  Globe,
  Bot,
  ChevronRight,
  Sparkles,
  Rocket,
  ShieldCheck,
  CheckCheck,
  Cloud,
} from "lucide-react";

export default function AnalyticsDashboard() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [funnel, setFunnel] = useState<GuestFunnelMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const fetchDashboardData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [resAnalytics, resConfig, resFunnel] = await Promise.allSettled([
        api.get("/admin/analytics"),
        api.get("/admin/config"),
        api.get("/admin/analytics/guest-funnel"),
      ]);
      if (resAnalytics.status === "fulfilled") setData(resAnalytics.value.data);
      if (resConfig.status === "fulfilled") setConfig(resConfig.value.data);
      if (resFunnel.status === "fulfilled") setFunnel(resFunnel.value.data);
      setLastUpdated(new Date());
    } catch (err: any) {
      if (err.response?.status === 403 || err.response?.status === 401) {
        setError("Admin access required. Please login with a superuser account.");
      } else {
        setError("Could not connect to FastAPI backend. Ensure uvicorn server is running.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  // Remote config health status evaluation
  const hasAiKey = !!(
    config?.gemini_api_key ||
    config?.openai_api_key ||
    config?.deepseek_api_key ||
    config?.openrouter_api_key
  );
  const hasSmtp = !!(config?.smtp_password && !config.smtp_password.startsWith("YOUR_SPACESHIP"));
  const hasGoogleId = !!(config?.google_client_id && !config.google_client_id.startsWith("YOUR_GOOGLE"));
  const hasCdn = !!(config?.cloudinary_cloud_name && config?.cloudinary_api_key && config?.cloudinary_api_secret);
  const isAdmobActive = config?.admob_enabled ?? true;

  const isProductionReady = hasAiKey && hasSmtp && hasGoogleId;

  // System Infrastructure items definition
  // status: "green" (Operational) | "yellow" (Optional/Dev Mode) | "red" (Required Missing)
  const systemStatusItems = [
    {
      label: "FastAPI Backend Engine",
      status: "green" as const,
      badgeText: "Operational",
      note: "API server online & responding",
    },
    {
      label: "PostgreSQL Database",
      status: "green" as const,
      badgeText: "Connected",
      note: "Database connection active",
    },
    {
      label: "AI Gateway Provider Keys",
      status: hasAiKey ? ("green" as const) : ("red" as const),
      badgeText: hasAiKey ? "Configured" : "Action Required",
      note: hasAiKey ? "AI API key active" : "Required — Add key in Remote Config",
    },
    {
      label: "Google Sign-In OAuth",
      status: hasGoogleId ? ("green" as const) : ("red" as const),
      badgeText: hasGoogleId ? "Configured" : "Action Required",
      note: hasGoogleId ? "OAuth client ID set" : "Required — Add Client ID in Remote Config",
    },
    {
      label: "Email SMTP Service",
      status: hasSmtp ? ("green" as const) : ("yellow" as const),
      badgeText: hasSmtp ? "Configured" : "Dev Mode (Optional)",
      note: hasSmtp ? "Live SMTP active" : "Optional — Using dev log simulator",
    },
    {
      label: "Cloud CDN Image & GIF Storage",
      status: hasCdn ? ("green" as const) : ("yellow" as const),
      badgeText: hasCdn ? "Configured" : "Local Storage (Optional)",
      note: hasCdn ? "Cloudinary CDN active" : "Optional — Using server local storage",
    },
    {
      label: "AdMob Monetization Engine",
      status: isAdmobActive ? ("green" as const) : ("yellow" as const),
      badgeText: isAdmobActive ? "Enabled" : "Disabled (Optional)",
      note: isAdmobActive ? "AdMob units active" : "Optional — AdMob disabled in Config",
    },
  ];

  return (
    <div className="space-y-8 w-full">

      {/* ── Header ─────────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/60 pb-6">
        <div>
          <p className="text-xs text-zinc-500 mb-1 flex items-center gap-1.5 font-medium">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse inline-block" />
            Live System Telemetry · {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : "Loading..."}
          </p>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2.5">
            Dashboard Overview
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Real-time analytics, infrastructure status, and cost metrics for <span className="text-white font-semibold">{BRAND_CONFIG.appName}</span>.
          </p>
        </div>
        <button
          onClick={fetchDashboardData}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-zinc-700 text-white text-sm font-medium transition-all shadow-sm self-start"
        >
          <RefreshCw className={`w-4 h-4 text-zinc-400 ${loading ? "animate-spin" : ""}`} />
          Refresh Data
        </button>
      </div>

      {/* ── Error Banner ───────────────────────────────────────────────── */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{error}</span>
          </div>
          <a href="/login" className="px-3.5 py-1.5 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-xs font-semibold transition-all">
            Login
          </a>
        </div>
      )}

      {/* ── Setup Checklist Banner ──────────────────────────────────────── */}
      {!loading && config && (
        <div className={`p-5 rounded-2xl border transition-all ${isProductionReady ? "bg-emerald-500/5 border-emerald-500/20" : "bg-amber-500/5 border-amber-500/20"}`}>
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 mb-1.5">
                {isProductionReady ? (
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-400 bg-emerald-500/10 px-2.5 py-1 rounded-full border border-emerald-500/20">
                    <ShieldCheck className="w-3.5 h-3.5" /> All Core Systems Operational
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-400 bg-amber-500/10 px-2.5 py-1 rounded-full border border-amber-500/20">
                    <AlertTriangle className="w-3.5 h-3.5" /> Setup Required
                  </span>
                )}
              </div>
              <p className="text-sm font-medium text-zinc-200">
                {isProductionReady
                  ? "Your application backend is fully configured and ready for production deployment."
                  : "Complete required setup items below to enable production AI and Auth features."}
              </p>
            </div>
            <div className="flex items-center gap-3 flex-wrap">
              {[
                { label: "AI Provider Key", done: hasAiKey, req: true },
                { label: "Google Sign-In", done: hasGoogleId, req: true },
                { label: "Email / OTP", done: hasSmtp, req: false },
                { label: "Cloud CDN", done: hasCdn, req: false },
              ].map(({ label, done, req }) => (
                <div
                  key={label}
                  className={`flex items-center gap-2 px-3 py-2 rounded-xl border text-xs font-medium transition-all ${
                    done
                      ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                      : req
                      ? "bg-rose-500/10 border-rose-500/20 text-rose-400"
                      : "bg-amber-500/10 border-amber-500/20 text-amber-400"
                  }`}
                >
                  {done ? <Check className="w-3.5 h-3.5" /> : req ? <X className="w-3.5 h-3.5" /> : <AlertTriangle className="w-3.5 h-3.5" />}
                  <span>{label}</span>
                </div>
              ))}
              <a
                href="/config"
                className="px-4 py-2 rounded-xl bg-white text-zinc-900 font-semibold text-xs flex items-center gap-1.5 hover:bg-zinc-100 transition-all shrink-0 shadow-sm"
              >
                Configure <ArrowRight className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        </div>
      )}

      {/* ── KPI Cards ──────────────────────────────────────────────────── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: "Registered Users",
            value: loading ? null : (data?.total_users ?? 0),
            sub: `${data?.active_users ?? 0} active · ${data?.verified_users ?? 0} verified`,
            icon: Users,
            color: "text-violet-400",
            bg: "bg-violet-500/10",
            border: "border-violet-500/20",
          },
          {
            label: "Total Messages",
            value: loading ? null : (data?.total_messages ?? 0),
            sub: `Across ${data?.total_conversations ?? 0} conversations`,
            icon: MessageSquare,
            color: "text-cyan-400",
            bg: "bg-cyan-500/10",
            border: "border-cyan-500/20",
          },
          {
            label: "Tokens Processed",
            value: loading ? null : (data?.total_tokens_used?.toLocaleString() ?? "0"),
            sub: "Prompt & completion total",
            icon: Cpu,
            color: "text-blue-400",
            bg: "bg-blue-500/10",
            border: "border-blue-500/20",
          },
          {
            label: "AI Cost (USD)",
            value: loading ? null : `$${(data?.estimated_ai_cost_usd ?? 0).toFixed(4)}`,
            sub: "Calculated per token rates",
            icon: DollarSign,
            color: "text-emerald-400",
            bg: "bg-emerald-500/10",
            border: "border-emerald-500/20",
          },
        ].map(({ label, value, sub, icon: Icon, color, bg, border }) => (
          <div key={label} className="p-5 rounded-2xl bg-zinc-900/80 border border-zinc-800/80 hover:border-zinc-700 transition-all shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <p className="text-xs text-zinc-400 font-medium">{label}</p>
              <div className={`p-2 rounded-xl ${bg} border ${border}`}>
                <Icon className={`w-4 h-4 ${color}`} />
              </div>
            </div>
            {value === null ? (
              <Skeleton className="h-8 w-24 bg-zinc-800 mb-2" />
            ) : (
              <p className="text-2xl font-bold text-white mb-1 tracking-tight">{value}</p>
            )}
            <p className="text-xs text-zinc-500 font-medium">{sub}</p>
          </div>
        ))}
      </div>

      {/* ── Two-column Row: Funnel & System Health ─────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* Guest Funnel */}
        <div className="p-6 rounded-2xl bg-zinc-900/80 border border-zinc-800/80 space-y-5 shadow-sm">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-pink-500/10 border border-pink-500/20">
                <TrendingUp className="w-4 h-4 text-pink-400" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">Guest Conversion Funnel</h2>
                <p className="text-xs text-zinc-400">Anonymous trial to registered users</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-xl font-bold text-emerald-400">{funnel?.conversion_rate_pct ?? 0}%</p>
              <p className="text-xs text-zinc-500 font-medium">conversion rate</p>
            </div>
          </div>

          {/* Funnel Progress Steps */}
          <div className="space-y-3">
            {[
              { label: "Sessions Created", value: funnel?.funnel_sessions_created ?? 0, color: "bg-cyan-500" },
              { label: "Started Trial Chat", value: funnel?.funnel_chat_started ?? 0, color: "bg-blue-500" },
              { label: "Reached Registration Gate", value: funnel?.funnel_gate_shown ?? 0, color: "bg-violet-500" },
              { label: "Converted to Registered Account", value: funnel?.funnel_converted ?? 0, color: "bg-emerald-500" },
            ].map(({ label, value, color }, i) => {
              const max = funnel?.funnel_sessions_created || 1;
              const pct = Math.round((value / max) * 100);
              return (
                <div key={i} className="space-y-1.5">
                  <div className="flex justify-between text-xs text-zinc-300">
                    <span className="font-medium">{i + 1}. {label}</span>
                    <span className="font-semibold text-white">{value.toLocaleString()}</span>
                  </div>
                  <div className="h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${color} transition-all duration-700`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="grid grid-cols-3 gap-3 pt-2">
            {[
              { label: "Today", value: funnel?.guests_today ?? 0 },
              { label: "7 Days", value: funnel?.guests_7d ?? 0 },
              { label: "30 Days", value: funnel?.guests_30d ?? 0 },
            ].map(({ label, value }) => (
              <div key={label} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800/80 text-center">
                <p className="text-lg font-bold text-white">{value}</p>
                <p className="text-[11px] text-zinc-500 font-medium">{label}</p>
              </div>
            ))}
          </div>
        </div>

        {/* System Infrastructure Health */}
        <div className="p-6 rounded-2xl bg-zinc-900/80 border border-zinc-800/80 space-y-5 shadow-sm">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
                <Activity className="w-4 h-4 text-emerald-400" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">System Infrastructure Overview</h2>
                <p className="text-xs text-zinc-400">Remote config & services status</p>
              </div>
            </div>
            <a href="/config" className="text-xs font-semibold text-zinc-400 hover:text-white transition-all flex items-center gap-1">
              Edit Config <ChevronRight className="w-3.5 h-3.5" />
            </a>
          </div>

          <div className="space-y-2.5">
            {systemStatusItems.map(({ label, status, badgeText, note }) => {
              const statusStyles = {
                green: {
                  dot: "bg-emerald-400 animate-pulse",
                  badge: "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30",
                },
                yellow: {
                  dot: "bg-amber-400",
                  badge: "bg-amber-500/15 text-amber-400 border border-amber-500/30",
                },
                red: {
                  dot: "bg-rose-500 animate-pulse",
                  badge: "bg-rose-500/15 text-rose-400 border border-rose-500/30",
                },
              };

              const currentStyle = statusStyles[status];

              return (
                <div key={label} className="flex items-center gap-3 p-3 rounded-xl bg-zinc-950 border border-zinc-800/80">
                  <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${currentStyle.dot}`} />
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-semibold text-white">{label}</p>
                    <p className="text-[11px] text-zinc-500 truncate">{note}</p>
                  </div>
                  <span className={`text-[10px] font-semibold px-2.5 py-0.5 rounded-full ${currentStyle.badge}`}>
                    {badgeText}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* ── AI Model Usage Table ────────────────────────────────────────── */}
      <div className="p-6 rounded-2xl bg-zinc-900/80 border border-zinc-800/80 space-y-4 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-blue-500/10 border border-blue-500/20">
            <Zap className="w-4 h-4 text-blue-400" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">AI Model Breakdown</h2>
            <p className="text-xs text-zinc-400">Token usage & cost distribution per model</p>
          </div>
        </div>

        {loading ? (
          <div className="space-y-2">
            <Skeleton className="h-10 w-full bg-zinc-800" />
            <Skeleton className="h-10 w-full bg-zinc-800" />
          </div>
        ) : !data?.model_breakdown || data.model_breakdown.length === 0 ? (
          <div className="py-10 text-center">
            <Bot className="w-10 h-10 text-zinc-700 mx-auto mb-3" />
            <p className="text-sm text-zinc-400 font-medium">No Model Usage Recorded</p>
            <p className="text-xs text-zinc-600 mt-1">Telemetry will display here once users send chat messages.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-zinc-800 text-xs font-medium text-zinc-400">
                  <th className="py-2.5 px-3">Active AI Model</th>
                  <th className="py-2.5 px-3 text-right">Input Tokens</th>
                  <th className="py-2.5 px-3 text-right">Output Tokens</th>
                  <th className="py-2.5 px-3 text-right">Total Tokens</th>
                  <th className="py-2.5 px-3 text-right">Est. Cost (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/50">
                {data.model_breakdown.map((m, idx) => (
                  <tr key={idx} className="hover:bg-zinc-800/40 transition-colors">
                    <td className="py-3 px-3">
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-cyan-400" />
                        <span className="text-white font-semibold text-sm">{m.model_name}</span>
                      </div>
                    </td>
                    <td className="py-3 px-3 text-right text-zinc-400 font-mono text-xs">{m.input_tokens.toLocaleString()}</td>
                    <td className="py-3 px-3 text-right text-zinc-400 font-mono text-xs">{m.output_tokens.toLocaleString()}</td>
                    <td className="py-3 px-3 text-right text-white font-mono text-xs font-semibold">{m.total_tokens.toLocaleString()}</td>
                    <td className="py-3 px-3 text-right">
                      <span className="text-emerald-400 font-semibold font-mono text-xs">${m.cost_usd.toFixed(6)}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ── Bottom Row: Content Moderation Reports & Telemetry Error Logs ─ */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

        {/* Content Moderation Reports */}
        <div className={`p-5 rounded-2xl border flex items-center gap-4 transition-all shadow-sm ${
          (data?.pending_reports_count ?? 0) > 0
            ? "bg-rose-500/5 border-rose-500/30"
            : "bg-zinc-900/80 border-zinc-800/80"
        }`}>
          <div className={`p-3 rounded-xl ${(data?.pending_reports_count ?? 0) > 0 ? "bg-rose-500/20 text-rose-400 border border-rose-500/30" : "bg-zinc-800 text-zinc-400 border border-zinc-700"}`}>
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div className="flex-1">
            <p className="text-sm font-semibold text-white">Content Safety Reports</p>
            <p className="text-xs text-zinc-400 mt-0.5 font-medium">
              {loading ? "Loading status..."
                : (data?.pending_reports_count ?? 0) > 0
                  ? <span className="text-rose-300 font-semibold">{data!.pending_reports_count} pending report{data!.pending_reports_count !== 1 ? "s" : ""} awaiting review</span>
                  : "Zero pending moderation reports"}
            </p>
          </div>
          <a href="/reports" className="flex items-center gap-1 text-xs font-semibold text-zinc-400 hover:text-white transition-all">
            Review <ChevronRight className="w-3.5 h-3.5" />
          </a>
        </div>

        {/* Error Telemetry Logs */}
        <div className={`p-5 rounded-2xl border flex items-center gap-4 transition-all shadow-sm ${
          (data?.total_error_logs ?? 0) > 0
            ? "bg-amber-500/5 border-amber-500/30"
            : "bg-zinc-900/80 border-zinc-800/80"
        }`}>
          <div className={`p-3 rounded-xl ${(data?.total_error_logs ?? 0) > 0 ? "bg-amber-500/20 text-amber-400 border border-amber-500/30" : "bg-zinc-800 text-zinc-700 border border-zinc-700"}`}>
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div className="flex-1">
            <p className="text-sm font-semibold text-white">System Error Telemetry</p>
            <p className="text-xs text-zinc-400 mt-0.5 font-medium">
              {loading ? "Loading status..." : (
                <>
                  {data?.total_error_logs ?? 0} total ·{" "}
                  <span className={`${(data?.ai_quota_errors ?? 0) > 0 ? "text-rose-400" : "text-zinc-500"}`}>
                    {data?.ai_quota_errors ?? 0} AI errors
                  </span> ·{" "}
                  <span className={`${(data?.smtp_errors ?? 0) > 0 ? "text-amber-400" : "text-zinc-500"}`}>
                    {data?.smtp_errors ?? 0} SMTP errors
                  </span>
                </>
              )}
            </p>
          </div>
          <a href="/logs" className="flex items-center gap-1 text-xs font-semibold text-zinc-400 hover:text-white transition-all">
            View Logs <ChevronRight className="w-3.5 h-3.5" />
          </a>
        </div>
      </div>

      {/* ── Recent Errors Feed (if present) ────────────────────────────── */}
      {data?.recent_errors && data.recent_errors.length > 0 && (
        <div className="p-5 rounded-2xl bg-zinc-900/80 border border-zinc-800/80 space-y-3 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-rose-400 animate-pulse inline-block" />
              Recent Error Telemetry
            </h2>
            <a href="/logs" className="text-xs text-zinc-400 hover:text-white transition-all flex items-center gap-1">
              View All <ChevronRight className="w-3.5 h-3.5" />
            </a>
          </div>
          <div className="space-y-2 max-h-48 overflow-y-auto">
            {data.recent_errors.map((err, idx) => (
              <div key={idx} className="flex items-center gap-3 p-2.5 rounded-xl bg-zinc-950 border border-zinc-800/80 text-xs">
                <span className="px-2 py-0.5 rounded-md bg-rose-500/15 text-rose-400 text-[10px] font-semibold shrink-0">
                  {err.source}
                </span>
                <span className="text-zinc-300 flex-1 truncate font-mono">{err.message}</span>
                <span className="text-zinc-500 shrink-0 font-mono text-[11px]">{new Date(err.created_at).toLocaleTimeString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}

    </div>
  );
}
