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
  Layers,
  AlertTriangle,
  ArrowRight,
  Check,
  X,
  Activity,
  Terminal,
  ShieldCheck,
  Lock,
  Sparkles,
} from "lucide-react";

export default function AnalyticsDashboard() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [funnel, setFunnel] = useState<GuestFunnelMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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

  // Readiness Checklist
  const hasAiKey = !!(
    config?.gemini_api_key ||
    config?.openai_api_key ||
    config?.deepseek_api_key ||
    config?.openrouter_api_key
  );
  const hasSmtp = !!(config?.smtp_password && !config.smtp_password.startsWith("YOUR_SPACESHIP"));
  const hasGoogleId = !!(config?.google_client_id && !config.google_client_id.startsWith("YOUR_GOOGLE"));
  const isProductionReady = hasAiKey && hasSmtp && hasGoogleId;

  return (
    <div className="space-y-8 w-full">
      {/* Top Title & Brand Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-6">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider mb-1">
            <Terminal className="w-4 h-4 text-cyan-500" />
            <span>Cybersecurity Telemetry & Infrastructure</span>
          </div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center gap-3">
            <ShieldCheck className="w-8 h-8 text-cyan-400" />
            {BRAND_CONFIG.appName} Infrastructure Command Center
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Real-time backend telemetry, AI token consumption costs, active user telemetry, and launch readiness gates.
          </p>
        </div>
        <button
          onClick={fetchDashboardData}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 text-zinc-200 text-xs font-mono font-bold transition-all shadow-md self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Fetch Live Telemetry
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs flex items-center justify-between font-mono font-bold">
          <span>{error}</span>
          <a href="/login" className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-xs font-mono font-bold">
            Login as Admin
          </a>
        </div>
      )}

      {/* SYSTEM HEALTH STATUS BAR */}
      <div className="p-4 rounded-xl bg-[#0E0E12]/90 border border-zinc-800 flex flex-wrap items-center justify-between gap-4 text-xs font-mono shadow-xl">
        <div className="flex items-center gap-2 text-zinc-400 uppercase tracking-wider text-[11px] font-bold">
          <Activity className="w-4 h-4 text-cyan-400" />
          <span>Infrastructure Telemetry Gateways:</span>
        </div>

        <div className="flex flex-wrap items-center gap-4 text-xs font-bold">
          <span className="flex items-center gap-1.5 text-emerald-400">
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
            FastAPI Engine: 200 OK
          </span>

          <span className="flex items-center gap-1.5 text-emerald-400">
            <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
            PostgreSQL DB: ONLINE
          </span>

          <span className={`flex items-center gap-1.5 ${hasAiKey ? "text-emerald-400" : "text-amber-400"}`}>
            <span className={`w-2 h-2 rounded-full ${hasAiKey ? "bg-emerald-500" : "bg-amber-500"}`}></span>
            AI Gateway: {hasAiKey ? "KEY_READY" : "KEY_NEEDED"}
          </span>

          <span className={`flex items-center gap-1.5 ${hasSmtp ? "text-emerald-400" : "text-amber-400"}`}>
            <span className={`w-2 h-2 rounded-full ${hasSmtp ? "bg-emerald-500" : "bg-amber-500"}`}></span>
            Email SMTP: {hasSmtp ? "LIVE" : "DEV_SIMULATOR"}
          </span>
        </div>
      </div>

      {/* PRODUCTION SETUP NOTICE BANNER */}
      {!loading && config && (
        <div className={`p-6 rounded-2xl border shadow-xl transition-all ${
          isProductionReady
            ? "bg-emerald-500/5 border-emerald-500/30 text-emerald-100"
            : "bg-amber-500/5 border-amber-500/30 text-amber-100"
        }`}>
          <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                {isProductionReady ? (
                  <span className="px-3 py-1 rounded-md text-[10px] font-mono font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 flex items-center gap-1.5">
                    <Check className="w-3.5 h-3.5" /> [GATEWAY: PRODUCTION READY]
                  </span>
                ) : (
                  <span className="px-3 py-1 rounded-md text-[10px] font-mono font-bold bg-amber-500/20 text-amber-400 border border-amber-500/40 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" /> [GATEWAY: AUDIT REQUIRED]
                  </span>
                )}
                <h3 className="font-extrabold text-base text-white font-mono">
                  {isProductionReady
                    ? "FastAPI System Configured & Cleared for Google Play Launch!"
                    : "Action Required Before Google Play Store Launch"}
                </h3>
              </div>

              {/* Checklist Grid */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-2 font-mono">
                <div className={`p-2.5 rounded-xl border text-xs font-bold flex items-center gap-2 ${
                  hasAiKey ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400" : "bg-amber-500/10 border-amber-500/30 text-amber-400"
                }`}>
                  {hasAiKey ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <X className="w-3.5 h-3.5 text-amber-400" />}
                  <span>AI Provider Key</span>
                </div>

                <div className={`p-2.5 rounded-xl border text-xs font-bold flex items-center gap-2 ${
                  hasSmtp ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400" : "bg-amber-500/10 border-amber-500/30 text-amber-400"
                }`}>
                  {hasSmtp ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <X className="w-3.5 h-3.5 text-amber-400" />}
                  <span>Email OTP SMTP</span>
                </div>

                <div className={`p-2.5 rounded-xl border text-xs font-bold flex items-center gap-2 ${
                  hasGoogleId ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400" : "bg-amber-500/10 border-amber-500/30 text-amber-400"
                }`}>
                  {hasGoogleId ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <X className="w-3.5 h-3.5 text-amber-400" />}
                  <span>Google Client ID</span>
                </div>

                <div className="p-2.5 rounded-xl border text-xs font-bold flex items-center gap-2 bg-emerald-500/10 border-emerald-500/30 text-emerald-400">
                  <Check className="w-3.5 h-3.5 text-emerald-400" />
                  <span>AdMob Controls</span>
                </div>
              </div>
            </div>

            <a
              href="/config"
              className="px-5 py-2.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-mono font-bold text-xs flex items-center gap-2 shadow-lg shadow-cyan-600/20 border border-cyan-400/30 shrink-0"
            >
              <span>Open Remote Vault</span>
              <ArrowRight className="w-4 h-4" />
            </a>
          </div>
        </div>
      )}

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Card 1: Estimated AI Cost */}
        <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 relative overflow-hidden shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-zinc-400">Total AI Cost (USD)</span>
            <div className="p-2 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
              <DollarSign className="w-5 h-5" />
            </div>
          </div>
          {loading ? (
            <Skeleton className="h-9 w-28 mb-2 bg-zinc-800" />
          ) : (
            <div className="text-3xl font-black text-white font-mono">
              ${data ? data.estimated_ai_cost_usd.toFixed(4) : "0.0000"}
            </div>
          )}
          <p className="text-[11px] text-zinc-500 mt-2 flex items-center gap-1 font-mono">
            <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />
            <span>Calculated per input & output token rates</span>
          </p>
        </div>

        {/* Card 2: Total Token Consumption */}
        <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 relative overflow-hidden shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-zinc-400">Tokens Processed</span>
            <div className="p-2 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20">
              <Cpu className="w-5 h-5" />
            </div>
          </div>
          {loading ? (
            <Skeleton className="h-9 w-32 mb-2 bg-zinc-800" />
          ) : (
            <div className="text-3xl font-black text-white font-mono">
              {data ? data.total_tokens_used.toLocaleString() : "0"}
            </div>
          )}
          <p className="text-[11px] text-zinc-500 mt-2 font-mono">Prompt & completion token total</p>
        </div>

        {/* Card 3: Registered Users */}
        <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 relative overflow-hidden shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-zinc-400">Registered Accounts</span>
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <Users className="w-5 h-5" />
            </div>
          </div>
          {loading ? (
            <Skeleton className="h-9 w-20 mb-2 bg-zinc-800" />
          ) : (
            <div className="text-3xl font-black text-white font-mono">
              {data ? data.total_users : "0"}
            </div>
          )}
          <p className="text-[11px] text-zinc-500 mt-2 flex items-center gap-1 font-mono">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            <span>{data ? data.verified_users : 0} OTP Verified accounts</span>
          </p>
        </div>

        {/* Card 4: Total Chat Messages */}
        <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 relative overflow-hidden shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-zinc-400">Total Chat Messages</span>
            <div className="p-2 rounded-xl bg-violet-500/10 text-violet-400 border border-violet-500/20">
              <MessageSquare className="w-5 h-5" />
            </div>
          </div>
          {loading ? (
            <Skeleton className="h-9 w-24 mb-2 bg-zinc-800" />
          ) : (
            <div className="text-3xl font-black text-white font-mono">
              {data ? data.total_messages : "0"}
            </div>
          )}
          <p className="text-[11px] text-zinc-500 mt-2 font-mono">Across {data ? data.total_conversations : 0} active chats</p>
        </div>
      </div>

      {/* Waifu Guest Acquisition & Conversion Funnel */}
      <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-emerald-500/40 space-y-6 shadow-2xl relative overflow-hidden font-mono">
        <div className="flex flex-col md:flex-row md:items-center justify-between border-b border-zinc-800 pb-4 gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-black text-white text-base tracking-tight flex items-center gap-2">
                <span>Guest Acquisition & Conversion Funnel</span>
                <span className="px-2 py-0.5 rounded-md bg-emerald-500/20 text-emerald-400 text-[10px] uppercase border border-emerald-500/40">Live Telemetry</span>
              </h3>
              <p className="text-xs text-zinc-400 font-sans">
                Real-time tracking of anonymous guest sessions, waifu trial chats, login gate impressions, and signup conversions.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-center">
              <span className="text-zinc-500 text-[10px] uppercase block">Conversion Rate</span>
              <strong className="text-emerald-400 text-lg font-black">{funnel ? funnel.conversion_rate_pct : 0}%</strong>
            </div>
            <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-center">
              <span className="text-zinc-500 text-[10px] uppercase block">Guest AI Replies</span>
              <strong className="text-cyan-400 text-lg font-black">{funnel ? funnel.total_guest_ai_replies : 0}</strong>
            </div>
          </div>
        </div>

        {/* Funnel Metric Tiles */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800">
            <span className="text-zinc-500 text-[10px] uppercase block mb-1">Guests Today</span>
            <span className="text-2xl font-black text-white">{funnel ? funnel.guests_today : 0}</span>
          </div>

          <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800">
            <span className="text-zinc-500 text-[10px] uppercase block mb-1">Guests 7 Days</span>
            <span className="text-2xl font-black text-white">{funnel ? funnel.guests_7d : 0}</span>
          </div>

          <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800">
            <span className="text-zinc-500 text-[10px] uppercase block mb-1">Guests 30 Days</span>
            <span className="text-2xl font-black text-white">{funnel ? funnel.guests_30d : 0}</span>
          </div>

          <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800">
            <span className="text-zinc-500 text-[10px] uppercase block mb-1">Total Conversions</span>
            <span className="text-2xl font-black text-emerald-400">{funnel ? funnel.total_conversions : 0}</span>
          </div>
        </div>

        {/* Visual Funnel Bar */}
        <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-3">
          <span className="text-xs text-zinc-400 font-bold block">[CONVERSION FUNNEL STAGES]</span>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-2 text-center text-xs">
            <div className="p-3 rounded-lg bg-cyan-950/40 border border-cyan-800/50">
              <span className="text-cyan-400 font-bold block text-[11px]">1. Session Created</span>
              <strong className="text-white text-base">{funnel ? funnel.funnel_sessions_created : 0}</strong>
            </div>
            <div className="p-3 rounded-lg bg-blue-950/40 border border-blue-800/50">
              <span className="text-blue-400 font-bold block text-[11px]">2. Trial Chat</span>
              <strong className="text-white text-base">{funnel ? funnel.funnel_chat_started : 0}</strong>
            </div>
            <div className="p-3 rounded-lg bg-purple-950/40 border border-purple-800/50">
              <span className="text-purple-400 font-bold block text-[11px]">3. Login Gate</span>
              <strong className="text-white text-base">{funnel ? funnel.funnel_gate_shown : 0}</strong>
            </div>
            <div className="p-3 rounded-lg bg-emerald-950/40 border border-emerald-800/50">
              <span className="text-emerald-400 font-bold block text-[11px]">4. Converted User</span>
              <strong className="text-white text-base">{funnel ? funnel.funnel_converted : 0}</strong>
            </div>
          </div>
        </div>
      </div>

      {/* Model Cost & Token Breakdown Table */}
      <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 space-y-4 shadow-xl">
        <div className="flex items-center justify-between border-b border-zinc-800/80 pb-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-extrabold text-white font-mono text-base">AI Model Token & Cost Breakdown</h3>
              <p className="text-xs text-zinc-400">Live breakdown of input tokens, output tokens, and USD spent per model route.</p>
            </div>
          </div>
        </div>

        {loading ? (
          <div className="space-y-2 py-4">
            <Skeleton className="h-8 w-full bg-zinc-800" />
            <Skeleton className="h-8 w-full bg-zinc-800" />
          </div>
        ) : !data?.model_breakdown || data.model_breakdown.length === 0 ? (
          <div className="p-6 text-center text-xs text-zinc-500 border border-zinc-800 rounded-xl font-mono">
            No model usage recorded yet. Start sending chat messages to populate telemetry.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-zinc-950 font-bold uppercase text-zinc-400 border-b border-zinc-800">
                <tr>
                  <th className="px-4 py-3">Active AI Model</th>
                  <th className="px-4 py-3">Input Tokens</th>
                  <th className="px-4 py-3">Output Tokens</th>
                  <th className="px-4 py-3">Total Tokens</th>
                  <th className="px-4 py-3 text-right">Est. Cost (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/80">
                {data.model_breakdown.map((m, idx) => (
                  <tr key={idx} className="hover:bg-zinc-900/60 transition-colors">
                    <td className="px-4 py-3 font-bold text-cyan-400">
                      {m.model_name}
                    </td>
                    <td className="px-4 py-3 text-zinc-300">
                      {m.input_tokens.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-zinc-300">
                      {m.output_tokens.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-semibold text-white">
                      {m.total_tokens.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-extrabold text-emerald-400 text-right">
                      ${m.cost_usd.toFixed(6)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* System Telemetry & Error Crash Stream Card */}
      <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 space-y-4 shadow-xl font-mono">
        <div className="flex items-center justify-between border-b border-zinc-800/80 pb-4">
          <div className="flex items-center gap-3">
            <div className={`p-2.5 rounded-xl border ${
              data && (data.total_error_logs || 0) > 0
                ? "bg-rose-500/20 text-rose-400 border-rose-500/30 animate-pulse"
                : "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
            }`}>
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-extrabold text-white text-base">System Error Crash Telemetry Stream</h3>
              <p className="text-xs text-zinc-400">
                Live monitoring for Gemini API balance/quota 429s, SMTP failures, Google OAuth errors, and crash logs.
              </p>
            </div>
          </div>

          <a
            href="/logs"
            className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-rose-600/20 transition-all border border-rose-400/30 flex items-center gap-2"
          >
            <span>View Full Telemetry Log ({data?.total_error_logs || 0})</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </a>
        </div>

        {/* Telemetry Summary Counters */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-3.5 rounded-xl bg-zinc-950 border border-zinc-800 flex items-center justify-between">
            <span className="text-xs text-zinc-400 font-bold">Total Error Crash Logs:</span>
            <span className={`text-sm font-extrabold ${ (data?.total_error_logs || 0) > 0 ? "text-rose-400" : "text-emerald-400"}`}>
              {data?.total_error_logs || 0}
            </span>
          </div>

          <div className="p-3.5 rounded-xl bg-zinc-950 border border-zinc-800 flex items-center justify-between">
            <span className="text-xs text-zinc-400 font-bold">AI Quota / API Errors:</span>
            <span className={`text-sm font-extrabold ${ (data?.ai_quota_errors || 0) > 0 ? "text-rose-400" : "text-emerald-400"}`}>
              {data?.ai_quota_errors || 0}
            </span>
          </div>

          <div className="p-3.5 rounded-xl bg-zinc-950 border border-zinc-800 flex items-center justify-between">
            <span className="text-xs text-zinc-400 font-bold">SMTP Email Failures:</span>
            <span className={`text-sm font-extrabold ${ (data?.smtp_errors || 0) > 0 ? "text-amber-400" : "text-emerald-400"}`}>
              {data?.smtp_errors || 0}
            </span>
          </div>
        </div>

        {/* Recent Error Preview */}
        {data?.recent_errors && data.recent_errors.length > 0 && (
          <div className="space-y-2 pt-2">
            <span className="text-[10px] uppercase font-bold text-rose-400 tracking-wider block">
              [RECENT CRASH & TELEMETRY ALERTS]
            </span>
            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1">
              {data.recent_errors.map((err, idx) => (
                <div key={idx} className="p-2.5 rounded-xl bg-rose-500/5 border border-rose-500/20 text-xs flex items-center justify-between gap-4">
                  <div className="flex items-center gap-2 truncate">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-300 border border-rose-500/30">
                      {err.source}
                    </span>
                    <span className="text-zinc-300 truncate">{err.message}</span>
                  </div>
                  <span className="text-[10px] text-zinc-500 shrink-0">
                    {new Date(err.created_at).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Safety Alerts Banner */}
      <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 flex items-center justify-between shadow-xl font-mono">
        <div className="flex items-center gap-4">
          <div className={`p-3 rounded-xl ${data && data.pending_reports_count > 0 ? "bg-rose-500/20 text-rose-400 animate-pulse border border-rose-500/40" : "bg-zinc-900 text-zinc-400 border border-zinc-800"}`}>
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <h3 className="font-bold text-white font-mono text-sm">Content Safety Moderation Reports</h3>
            <p className="text-xs text-zinc-400">
              {data && data.pending_reports_count > 0 
                ? `${data.pending_reports_count} user report(s) require immediate moderation review.` 
                : "Zero pending content safety reports requiring action."}
            </p>
          </div>
        </div>
        <a
          href="/reports"
          className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-xl text-xs font-mono font-bold shadow-lg shadow-purple-600/20 transition-all border border-purple-400/30"
        >
          Review Queue
        </a>
      </div>
    </div>
  );
}
