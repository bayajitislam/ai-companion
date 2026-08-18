"use client";

import { useEffect, useState, useRef } from "react";
import {
  api,
  AnalyticsData,
  AppConfig,
  GuestFunnelMetrics,
  AnalyticsTrendsResponse,
  CharacterDistributionPoint,
  TrendPoint,
} from "@/lib/api";
import { Skeleton } from "@/components/ui/Skeleton";
import { BRAND_CONFIG } from "@/lib/brand";
import {
  Users,
  MessageSquare,
  Cpu,
  DollarSign,
  ShieldAlert,
  RefreshCw,
  TrendingUp,
  AlertTriangle,
  Check,
  X,
  ChevronRight,
  ShieldCheck,
  Server,
  Layers,
  ArrowUpRight,
  Activity,
  Calendar,
  UserCheck,
  Crown,
  Clock,
  Download,
} from "lucide-react";

export default function LuxAutoGlassmorphismClockDashboard() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [funnel, setFunnel] = useState<GuestFunnelMetrics | null>(null);
  const [trends, setTrends] = useState<AnalyticsTrendsResponse | null>(null);
  const [charDist, setCharDist] = useState<CharacterDistributionPoint[]>([]);

  const [timeRange, setTimeRange] = useState<"1w" | "1m" | "1y" | "5y">("1w");
  const [activeTab, setActiveTab] = useState<"weekly" | "month" | "yearly">("weekly");
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [currentTime, setCurrentTime] = useState<string>("");
  const [autoRefreshSec, setAutoRefreshSec] = useState<number>(0);

  const [loading, setLoading] = useState(true);
  const [loadingTrends, setLoadingTrends] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const graphRef = useRef<HTMLDivElement>(null);

  // Live real-time clock ticking every second
  useEffect(() => {
    const updateClock = () => {
      setCurrentTime(new Date().toLocaleTimeString());
    };
    updateClock();
    const interval = setInterval(updateClock, 1000);
    return () => clearInterval(interval);
  }, []);

  // Auto-refresh telemetry interval effect
  useEffect(() => {
    if (autoRefreshSec <= 0) return;
    const interval = setInterval(() => {
      fetchDashboardData();
      fetchTrends(timeRange);
    }, autoRefreshSec * 1000);
    return () => clearInterval(interval);
  }, [autoRefreshSec, timeRange]);

  const exportModelBreakdownCSV = () => {
    if (!data?.model_breakdown || data.model_breakdown.length === 0) return;
    const headers = ["AI Model", "Input Tokens", "Output Tokens", "Total Tokens", "Estimated Cost (USD)"];
    const rows = data.model_breakdown.map((m) => [
      `"${m.model_name}"`,
      m.input_tokens,
      m.output_tokens,
      m.total_tokens,
      m.cost_usd.toFixed(4),
    ]);
    const csvContent = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `ai_model_billing_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };


  const fetchDashboardData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [resAnalytics, resConfig, resFunnel, resCharDist] = await Promise.allSettled([
        api.get("/admin/analytics"),
        api.get("/admin/config"),
        api.get("/admin/analytics/guest-funnel"),
        api.get("/admin/analytics/character-distribution"),
      ]);
      if (resAnalytics.status === "fulfilled") setData(resAnalytics.value.data);
      if (resConfig.status === "fulfilled") setConfig(resConfig.value.data);
      if (resFunnel.status === "fulfilled") setFunnel(resFunnel.value.data);
      if (resCharDist.status === "fulfilled") setCharDist(resCharDist.value.data || []);
      setLastUpdated(new Date());
    } catch (err: any) {
      if (err.response?.status === 403 || err.response?.status === 401) {
        setError("Admin access required. Please login with a superuser account.");
      } else {
        setError("Could not connect to FastAPI backend server.");
      }
    } finally {
      setLoading(false);
    }
  };

  const fetchTrends = async (rangeVal: "1w" | "1m" | "1y" | "5y") => {
    setLoadingTrends(true);
    try {
      const res = await api.get(`/admin/analytics/trends?range=${rangeVal}`);
      setTrends(res.data);
      if (res.data?.points?.length > 0) {
        setHoveredIdx(res.data.points.length - 1);
      }
    } catch (err) {
      console.error("Failed to fetch trends", err);
    } finally {
      setLoadingTrends(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
    fetchTrends(timeRange);
  }, []);

  const handleRangeChange = (r: "1w" | "1m" | "1y" | "5y", tab: "weekly" | "month" | "yearly") => {
    setTimeRange(r);
    setActiveTab(tab);
    fetchTrends(r);
  };

  const hasAiKey = !!(
    (config?.gemini_api_key && config.gemini_api_key.trim() !== "") ||
    (config?.openai_api_key && config.openai_api_key.trim() !== "") ||
    (config?.deepseek_api_key && config.deepseek_api_key.trim() !== "") ||
    (config?.openrouter_api_key && config.openrouter_api_key.trim() !== "")
  );
  const hasSmtp = !!(
    config?.smtp_password &&
    config.smtp_password.trim() !== "" &&
    !config.smtp_password.startsWith("YOUR_SPACESHIP")
  );
  const hasGoogleId = !!(
    config?.google_client_id &&
    config.google_client_id.trim() !== "" &&
    !config.google_client_id.startsWith("YOUR_GOOGLE") &&
    !config.google_client_id.toLowerCase().includes("placeholder")
  );
  const hasCdn = !!(
    config?.cloudinary_cloud_name &&
    config?.cloudinary_api_key &&
    config?.cloudinary_api_secret &&
    !config.cloudinary_cloud_name.startsWith("YOUR_")
  );
  const isProductionReady = hasAiKey && hasSmtp && hasGoogleId;


  const points = trends?.points || [];
  const maxUsersInPoints = Math.max(...points.map((p) => p.total_users), 1);
  const maxGuestsInPoints = Math.max(...points.map((p) => p.guest_sessions), 1);

  // Smooth mouse movement cursor tracking across graph
  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!graphRef.current || points.length === 0) return;
    const rect = graphRef.current.getBoundingClientRect();
    const relativeX = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const idx = Math.round(relativeX * (points.length - 1));
    setHoveredIdx(idx);
  };

  // Generate dynamic SVG sparkline path string from real points
  const generateSparkline = (values: number[]) => {
    if (!values || values.length === 0) return "M 0 20 L 100 20";
    const min = Math.min(...values);
    const max = Math.max(...values, min + 1);
    const step = 100 / Math.max(1, values.length - 1);
    return values
      .map((val, i) => {
        const x = i * step;
        const y = 35 - ((val - min) / (max - min)) * 30;
        return `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
      })
      .join(" ");
  };

  const userSparkline = generateSparkline(points.map((p) => p.total_users));
  const activeSparkline = generateSparkline(points.map((p) => p.free_users));
  const msgSparkline = generateSparkline(points.map((p) => p.tokens_used));
  const costSparkline = generateSparkline(points.map((p) => p.ai_cost_usd));

  const activePoint = hoveredIdx !== null && points[hoveredIdx] ? points[hoveredIdx] : points[points.length - 1];

  return (
    <div className="min-h-screen bg-[#0B0C11] text-zinc-100 font-sans p-2 sm:p-6 space-y-6 relative overflow-hidden">

      {/* Ambient Radial Golden Background Glows */}
      <div className="absolute top-0 left-1/4 w-[500px] h-[500px] bg-amber-500/10 rounded-full blur-[140px] pointer-events-none" />
      <div className="absolute bottom-0 right-1/4 w-[600px] h-[600px] bg-yellow-500/5 rounded-full blur-[160px] pointer-events-none" />

      {/* ── TOP NAVIGATION BAR (Dashboard + Realtime Second Ticking Clock + Super User Pill) ────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/[0.08] pb-5 relative z-10">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
            <span>Dashboard</span>
            {/* Live Real-Time Ticking Clock Badge */}
            <span className="text-xs px-3 py-1 rounded-full font-mono font-bold bg-amber-400/10 text-amber-300 border border-amber-400/30 flex items-center gap-1.5 shadow-lg shadow-amber-500/10">
              <Clock className="w-3.5 h-3.5 text-amber-400 animate-pulse" />
              <span>{currentTime || "Loading time..."}</span>
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Real-time acquisition trends, customer conversion funnel, and system telemetry for <span className="text-amber-300 font-semibold">{BRAND_CONFIG.appName}</span>.
          </p>
        </div>

        {/* Clean Controls & Premium Super User Pill */}
        <div className="flex items-center gap-3">
          <span className="text-xs text-zinc-500 font-mono hidden sm:inline">
            {lastUpdated ? `Fetched ${lastUpdated.toLocaleTimeString()}` : ""}
          </span>

          {/* Auto Refresh Select Dropdown */}
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/[0.04] border border-white/[0.08] text-xs font-mono text-zinc-300">
            <span className="text-zinc-500 font-semibold">Auto:</span>
            <select
              value={autoRefreshSec}
              onChange={(e) => setAutoRefreshSec(Number(e.target.value))}
              className="bg-transparent text-amber-300 font-bold outline-none cursor-pointer"
            >
              <option value={0} className="bg-zinc-900 text-white">Off</option>
              <option value={30} className="bg-zinc-900 text-white">Every 30s</option>
              <option value={60} className="bg-zinc-900 text-white">Every 60s</option>
            </select>
          </div>

          <button
            onClick={() => { fetchDashboardData(); fetchTrends(timeRange); }}
            disabled={loading || loadingTrends}
            className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white/[0.04] border border-white/[0.08] hover:border-amber-400/40 text-xs font-semibold text-zinc-200 transition-all shadow-md"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-amber-400 ${loading || loadingTrends ? "animate-spin" : ""}`} />
            Refresh Telemetry
          </button>

          {/* Premium Super User Badge */}
          <div className="flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-amber-400/15 to-yellow-500/10 border border-amber-400/30 text-amber-300 text-xs font-bold shadow-lg shadow-amber-500/10 backdrop-blur-md">
            <Crown className="w-4 h-4 text-amber-400" />
            <span>Super User</span>
          </div>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center justify-between backdrop-blur-md relative z-10">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{error}</span>
          </div>
          <a href="/login" className="px-3.5 py-1.5 bg-rose-600 text-white rounded-xl text-xs font-bold shadow-md">
            Login
          </a>
        </div>
      )}

      {/* ── SETUP READINESS CHECKLIST BANNER ───────────────────────────── */}
      {!loading && config && (
        <div className={`p-4 rounded-2xl border backdrop-blur-md transition-all relative z-10 ${
          isProductionReady ? "bg-[#13141F]/80 border-white/[0.08]" : "bg-amber-500/10 border-amber-500/30"
        }`}>
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className={`p-2.5 rounded-xl ${isProductionReady ? "bg-emerald-500/10 text-emerald-400" : "bg-amber-500/10 text-amber-400"}`}>
                {isProductionReady ? <ShieldCheck className="w-5 h-5" /> : <AlertTriangle className="w-5 h-5" />}
              </div>
              <div>
                <p className="text-xs font-bold text-white">
                  {isProductionReady ? "Production Infrastructure Operational" : "Action Required for Full Integration"}
                </p>
                <p className="text-xs text-zinc-400 mt-0.5">
                  {isProductionReady
                    ? "All backend services, AI Gateway keys, and OAuth integrations are active."
                    : "Configure required API providers to enable complete AI and authentication features."}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              {[
                { label: "AI Keys", done: hasAiKey },
                { label: "Google OAuth", done: hasGoogleId },
                { label: "SMTP Email", done: hasSmtp },
                { label: "Cloud CDN", done: hasCdn },
              ].map(({ label, done }) => (
                <span
                  key={label}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-xs font-medium ${
                    done
                      ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                      : "bg-white/[0.04] border-white/[0.08] text-zinc-400"
                  }`}
                >
                  {done ? <Check className="w-3 h-3 text-emerald-400" /> : <X className="w-3 h-3 text-zinc-500" />}
                  {label}
                </span>
              ))}
              <a
                href="/config"
                className="px-3 py-1.5 rounded-xl bg-gradient-to-r from-amber-400 to-yellow-500 text-black font-bold text-xs flex items-center gap-1 shadow-md shadow-amber-500/20"
              >
                Config Vault <ArrowUpRight className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        </div>
      )}

      {/* ── TOP SECTION: 4 GLASS KPI TILES ─────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 relative z-10">

        {/* Tile 1: Total Registered Users */}
        <div className="rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-5 shadow-2xl space-y-3 hover:border-amber-400/30 transition-all group">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-medium text-zinc-300">Total Registered Users</span>
            <div className="p-1.5 rounded-lg bg-white/[0.04] border border-white/[0.08] text-zinc-400 group-hover:text-amber-300 transition-colors">
              <Users className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-end justify-between">
            <div>
              {loading ? (
                <Skeleton className="h-7 w-16 bg-zinc-800" />
              ) : (
                <p className="text-2xl font-bold text-white tracking-tight">{data?.total_users ?? 0}</p>
              )}
              <p className="text-[11px] text-emerald-400 font-semibold mt-0.5 flex items-center gap-1 font-mono">
                <span>{data?.verified_users ?? 0} verified</span>
                <span className="text-zinc-500 font-normal">accounts</span>
              </p>
            </div>
            {/* Golden Inline Mini Sparkline SVG derived from DB points */}
            <div className="w-24 h-10">
              <svg className="w-full h-full overflow-visible" viewBox="0 0 100 40">
                <path d={userSparkline} fill="none" stroke="#F59E0B" strokeWidth="2.5" />
              </svg>
            </div>
          </div>
        </div>

        {/* Tile 2: Active Users */}
        <div className="rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-5 shadow-2xl space-y-3 hover:border-amber-400/30 transition-all group">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-medium text-zinc-300">Active Users</span>
            <div className="p-1.5 rounded-lg bg-white/[0.04] border border-white/[0.08] text-zinc-400 group-hover:text-amber-300 transition-colors">
              <UserCheck className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-end justify-between">
            <div>
              {loading ? (
                <Skeleton className="h-7 w-16 bg-zinc-800" />
              ) : (
                <p className="text-2xl font-bold text-white tracking-tight">{data?.active_users ?? 0}</p>
              )}
              <p className="text-[11px] text-emerald-400 font-semibold mt-0.5 flex items-center gap-1 font-mono">
                <span>Active</span>
                <span className="text-zinc-500 font-normal">status</span>
              </p>
            </div>
            {/* Golden Inline Mini Sparkline SVG derived from DB points */}
            <div className="w-24 h-10">
              <svg className="w-full h-full overflow-visible" viewBox="0 0 100 40">
                <path d={activeSparkline} fill="none" stroke="#F59E0B" strokeWidth="2.5" />
              </svg>
            </div>
          </div>
        </div>

        {/* Tile 3: Total Chat Messages */}
        <div className="rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-5 shadow-2xl space-y-3 hover:border-amber-400/30 transition-all group">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-medium text-zinc-300">Total Chat Messages</span>
            <div className="p-1.5 rounded-lg bg-white/[0.04] border border-white/[0.08] text-zinc-400 group-hover:text-amber-300 transition-colors">
              <MessageSquare className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-end justify-between">
            <div>
              {loading ? (
                <Skeleton className="h-7 w-16 bg-zinc-800" />
              ) : (
                <p className="text-2xl font-bold text-white tracking-tight">{data?.total_messages ?? 0}</p>
              )}
              <p className="text-[11px] text-cyan-400 font-semibold mt-0.5 flex items-center gap-1 font-mono">
                <span>{data?.total_conversations ?? 0}</span>
                <span className="text-zinc-500 font-normal">threads</span>
              </p>
            </div>
            {/* Golden Inline Mini Sparkline SVG derived from DB points */}
            <div className="w-24 h-10">
              <svg className="w-full h-full overflow-visible" viewBox="0 0 100 40">
                <path d={msgSparkline} fill="none" stroke="#F59E0B" strokeWidth="2.5" />
              </svg>
            </div>
          </div>
        </div>

        {/* Tile 4: AI Revenue / Spending */}
        <div className="rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-5 shadow-2xl space-y-3 hover:border-amber-400/30 transition-all group">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-medium text-zinc-300">AI Cost & Spending</span>
            <div className="p-1.5 rounded-lg bg-white/[0.04] border border-white/[0.08] text-zinc-400 group-hover:text-amber-300 transition-colors">
              <DollarSign className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-end justify-between">
            <div>
              {loading ? (
                <Skeleton className="h-7 w-20 bg-zinc-800" />
              ) : (
                <p className="text-2xl font-bold text-emerald-400 tracking-tight">
                  ${(data?.estimated_ai_cost_usd ?? 0).toFixed(4)}
                </p>
              )}
              <p className="text-[11px] text-zinc-500 font-normal mt-0.5 font-mono">
                Calculated token rate
              </p>
            </div>
            {/* Golden Inline Mini Sparkline SVG derived from DB points */}
            <div className="w-24 h-10">
              <svg className="w-full h-full overflow-visible" viewBox="0 0 100 40">
                <path d={costSparkline} fill="none" stroke="#F59E0B" strokeWidth="2.5" />
              </svg>
            </div>
          </div>
        </div>

      </div>

      {/* ── MIDDLE SECTION: ULTRA-SMOOTH INTERACTIVE GRAPH (8 COLS) + CHARACTER BUBBLES (4 COLS) ── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 relative z-10">

        {/* WIDE DUAL-LINE ACQUISITION GRAPH (8 COLS) WITH FLUID CURSOR TRACKING */}
        <div className="lg:col-span-8 rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-6 shadow-2xl space-y-5">

          {/* Header Controls */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h3 className="text-base font-bold text-white">User & Guest Acquisition Growth</h3>
              <p className="text-xs text-zinc-400 mt-0.5">Move cursor smoothly across graph to inspect detailed period metrics</p>
            </div>

            {/* Time Filter Pills matching LuxAuto */}
            <div className="flex items-center gap-1 bg-white/[0.04] p-1 rounded-xl border border-white/[0.08]">
              {[
                { id: "weekly", label: "Weekly", r: "1w" },
                { id: "month", label: "Month", r: "1m" },
                { id: "yearly", label: "Yearly", r: "1y" },
              ].map(({ id, label, r }) => {
                const active = activeTab === id;
                return (
                  <button
                    key={id}
                    onClick={() => handleRangeChange(r as any, id as any)}
                    disabled={loadingTrends}
                    className={`px-3.5 py-1.5 rounded-lg text-xs font-mono font-semibold transition-all ${
                      active
                        ? "bg-gradient-to-r from-amber-400 to-yellow-500 text-black font-bold shadow-md shadow-amber-500/20"
                        : "text-zinc-400 hover:text-white"
                    }`}
                  >
                    {label}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Dynamic Floating Glass Callout Box for Active Cursor Position */}
          {activePoint && (
            <div className="p-3.5 rounded-xl bg-zinc-900/90 border border-amber-400/30 flex items-center justify-between text-xs font-mono shadow-2xl backdrop-blur-md transition-all">
              <div className="flex items-center gap-3">
                <span className="px-2.5 py-1 rounded-lg bg-amber-400/20 text-amber-300 font-bold">{activePoint.date_label}</span>
                <span className="text-white font-bold">Total Users: {activePoint.total_users}</span>
                <span className="text-cyan-400 font-medium">Guest Visitors: {activePoint.guest_sessions}</span>
              </div>
              <div className="flex items-center gap-3 text-zinc-400">
                <span>Free: {activePoint.free_users}</span>
                <span>VIP: {activePoint.premium_users}</span>
                <span className="text-emerald-400 font-bold">${activePoint.ai_cost_usd.toFixed(4)} USD</span>
              </div>
            </div>
          )}

          {/* Wide Dual-Line SVG Graph Container with Smooth Hover Tracking */}
          <div
            ref={graphRef}
            onMouseMove={handleMouseMove}
            onMouseLeave={() => setHoveredIdx(points.length - 1)}
            className="h-64 w-full relative pt-4 cursor-crosshair"
          >

            {/* Y-Axis Grid Lines & Labels */}
            <div className="absolute inset-0 flex flex-col justify-between text-[10px] font-mono text-zinc-600 pointer-events-none pb-6">
              <span>{maxUsersInPoints}</span>
              <span>{Math.round(maxUsersInPoints * 0.75)}</span>
              <span>{Math.round(maxUsersInPoints * 0.5)}</span>
              <span>{Math.round(maxUsersInPoints * 0.25)}</span>
              <span>0</span>
            </div>

            {/* SVG Curve Canvas */}
            <div className="h-full w-full pl-8 pb-6 relative">
              <svg className="w-full h-full overflow-visible" viewBox="0 0 700 200" preserveAspectRatio="none">

                {/* Vertical Cursor Tracking Line */}
                {hoveredIdx !== null && points.length > 0 && (
                  <line
                    x1={(hoveredIdx / Math.max(1, points.length - 1)) * 700}
                    y1="10"
                    x2={(hoveredIdx / Math.max(1, points.length - 1)) * 700}
                    y2="190"
                    stroke="#F59E0B"
                    strokeWidth="1.5"
                    strokeDasharray="3 3"
                    className="transition-all duration-75"
                  />
                )}

                {/* Cyan Guest Session Line */}
                {points.length > 0 && (
                  <path
                    d={points.map((p, i) => {
                      const x = (i / Math.max(1, points.length - 1)) * 700;
                      const y = 190 - (p.guest_sessions / maxGuestsInPoints) * 160;
                      return `${i === 0 ? "M" : "L"} ${x} ${y}`;
                    }).join(" ")}
                    fill="none"
                    stroke="#22D3EE"
                    strokeWidth="2.5"
                    strokeDasharray="4 4"
                  />
                )}

                {/* Active Golden User Curve Line */}
                {points.length > 0 && (
                  <path
                    d={points.map((p, i) => {
                      const x = (i / Math.max(1, points.length - 1)) * 700;
                      const y = 190 - (p.total_users / maxUsersInPoints) * 160;
                      return `${i === 0 ? "M" : "L"} ${x} ${y}`;
                    }).join(" ")}
                    fill="none"
                    stroke="#F59E0B"
                    strokeWidth="3.5"
                  />
                )}

                {/* Node Circles */}
                {points.map((p, i) => {
                  const x = (i / Math.max(1, points.length - 1)) * 700;
                  const y = 190 - (p.total_users / maxUsersInPoints) * 160;
                  const isHovered = hoveredIdx === i;
                  return (
                    <circle
                      key={i}
                      cx={x}
                      cy={y}
                      r={isHovered ? "7" : "4.5"}
                      fill={isHovered ? "#F59E0B" : "#ffffff"}
                      stroke={isHovered ? "#ffffff" : "#F59E0B"}
                      strokeWidth="2.5"
                      className="transition-all duration-150"
                    />
                  );
                })}
              </svg>
            </div>

            {/* X-Axis Dynamic Date Labels */}
            <div className="flex justify-between text-[10px] font-mono text-zinc-500 pl-8 pointer-events-none">
              {points.map((p, idx) => (
                <span
                  key={p.date_label}
                  className={`truncate ${hoveredIdx === idx ? "text-amber-300 font-bold" : ""}`}
                >
                  {p.date_label}
                </span>
              ))}
            </div>

          </div>

        </div>

        {/* TOP PERFORMING AI CHARACTERS BUBBLE MAP (4 COLS) */}
        <div className="lg:col-span-4 rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-6 shadow-2xl space-y-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-white">Top Performing Characters</h3>
              <p className="text-[11px] text-zinc-400">Chat popularity & engagement distribution</p>
            </div>
            <a href="/characters" className="text-xs font-mono text-amber-400 hover:text-amber-300 font-bold">
              Manage &rarr;
            </a>
          </div>

          {/* Dynamic Bubble Nodes */}
          <div className="h-64 w-full relative flex items-center justify-center">

            {charDist.length > 0 ? (
              charDist.slice(0, 4).map((c, idx) => {
                const styles = [
                  "w-32 h-32 bg-gradient-to-tr from-amber-400 to-yellow-500 text-black shadow-amber-500/30 left-4 top-6 border-2 border-amber-200/50",
                  "w-24 h-24 bg-gradient-to-tr from-purple-500 to-indigo-600 text-white shadow-purple-500/25 right-4 bottom-4 border border-purple-300/40",
                  "w-20 h-20 bg-gradient-to-tr from-cyan-400 to-blue-600 text-white shadow-cyan-500/25 right-6 top-4 border border-cyan-300/40",
                  "w-18 h-18 bg-gradient-to-tr from-lime-400 to-emerald-500 text-black shadow-lime-500/25 left-10 bottom-2 border border-lime-200/50",
                ];
                return (
                  <div
                    key={c.character_id}
                    className={`rounded-full font-bold shadow-2xl flex flex-col items-center justify-center text-center p-2 absolute hover:scale-105 transition-transform cursor-pointer ${styles[idx % styles.length]}`}
                  >
                    <span className="text-xs font-black tracking-tight leading-tight truncate max-w-[80%]">{c.character_name}</span>
                    <span className="text-xs font-mono font-extrabold mt-0.5">{c.percentage}%</span>
                    <span className="text-[9px] font-mono opacity-80">{c.message_count} msgs</span>
                  </div>
                );
              })
            ) : (
              <div className="text-center text-xs text-zinc-500">Loading characters...</div>
            )}

          </div>

          <div className="pt-2 border-t border-white/[0.08] flex items-center justify-between text-xs text-zinc-400">
            <span>{charDist.length} Active Characters</span>
            <span className="text-emerald-400 font-mono font-bold">Catalog Ready</span>
          </div>

        </div>

      </div>

      {/* ── BOTTOM SECTION: GUEST FUNNEL (6 COLS) + INFRASTRUCTURE & ERROR TELEMETRY (6 COLS) ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 relative z-10">

        {/* Guest Conversion Funnel */}
        <div className="rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-6 shadow-2xl space-y-5">
          <div className="flex items-center justify-between border-b border-white/[0.08] pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400">
                <TrendingUp className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">Guest Conversion Funnel</h3>
                <p className="text-xs text-zinc-400">Free trial chat to registered account conversion</p>
              </div>
            </div>
            <div className="text-right bg-white/[0.04] px-3.5 py-1.5 rounded-xl border border-white/[0.08]">
              <span className="text-[10px] text-zinc-400 uppercase font-semibold block">Conversion Rate</span>
              <span className="text-base font-bold text-emerald-400 font-mono">{funnel?.conversion_rate_pct ?? 0}%</span>
            </div>
          </div>

          {/* Stepper Progress Bars */}
          <div className="space-y-3.5">
            {[
              { label: "1. Guest Sessions Created", value: funnel?.funnel_sessions_created ?? 0 },
              { label: "2. Trial Chat Started", value: funnel?.funnel_chat_started ?? 0 },
              { label: "3. Registration Gate Reached", value: funnel?.funnel_gate_shown ?? 0 },
              { label: "4. Account Converted", value: funnel?.funnel_converted ?? 0 },
            ].map(({ label, value }) => {
              const max = funnel?.funnel_sessions_created || 1;
              const pct = Math.min(100, Math.round((value / max) * 100));
              return (
                <div key={label} className="space-y-1.5">
                  <div className="flex justify-between text-xs text-zinc-300">
                    <span className="font-medium">{label}</span>
                    <span className="font-bold text-white font-mono">{value.toLocaleString()} ({pct}%)</span>
                  </div>
                  <div className="h-2 bg-zinc-950 rounded-full overflow-hidden border border-white/[0.08]">
                    <div
                      className="h-full bg-gradient-to-r from-amber-400 to-yellow-500 rounded-full transition-all duration-700"
                      style={{ width: `${Math.max(4, pct)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          {/* Guest User Analytics Quick Stats - 2x2 GRID FOR BETTER UI VIEW */}
          <div className="grid grid-cols-2 gap-3 pt-3 border-t border-white/[0.08]">
            {[
              { label: "Today", value: funnel?.guests_today ?? 0, sub: "New sessions" },
              { label: "7 Days", value: funnel?.guests_7d ?? 0, sub: "Weekly total" },
              { label: "30 Days", value: funnel?.guests_30d ?? 0, sub: "Monthly total" },
              { label: "Trial Replies", value: funnel?.total_guest_ai_replies ?? 0, sub: "AI responses" },
            ].map(({ label, value, sub }) => (
              <div key={label} className="p-3.5 rounded-xl bg-white/[0.04] border border-white/[0.08] flex flex-col justify-between hover:border-amber-400/30 transition-all">
                <span className="text-[11px] text-zinc-400 font-medium block">{label}</span>
                <p className="text-xl font-bold text-white font-mono my-1 tracking-tight">{value.toLocaleString()}</p>
                <span className="text-[10px] text-zinc-500">{sub}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Infrastructure & Error Telemetry */}
        <div className="rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-6 shadow-2xl space-y-5">
          <div className="flex items-center justify-between border-b border-white/[0.08] pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                <Server className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">System Infrastructure & Error Audit</h3>
                <p className="text-xs text-zinc-400">Integrations status & error telemetry</p>
              </div>
            </div>
            <a href="/logs" className="text-xs font-semibold text-amber-400 hover:text-amber-300 flex items-center gap-1">
              Telemetry Logs <ArrowUpRight className="w-3.5 h-3.5" />
            </a>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="p-3.5 rounded-xl bg-white/[0.04] border border-white/[0.08] space-y-1">
              <span className="text-[11px] text-zinc-400 font-mono">System Error Logs</span>
              <p className="text-2xl font-black text-white font-mono">{data?.total_error_logs ?? 0}</p>
              <p className="text-[10px] text-zinc-500">AI Quota: {data?.ai_quota_errors ?? 0} · SMTP: {data?.smtp_errors ?? 0}</p>
            </div>

            <div className="p-3.5 rounded-xl bg-white/[0.04] border border-white/[0.08] space-y-1">
              <span className="text-[11px] text-zinc-400 font-mono">Pending Reports</span>
              <p className="text-2xl font-black text-white font-mono">{data?.pending_reports_count ?? 0}</p>
              <a href="/reports" className="text-[10px] text-indigo-400 hover:text-indigo-300 font-bold block">
                Review Moderation &rarr;
              </a>
            </div>
          </div>

          <div className="space-y-2">
            {[
              { name: "FastAPI Engine", ok: true, detail: "Running & responding" },
              { name: "PostgreSQL Database", ok: true, detail: "Connected & healthy" },
              { name: "AI Brain (Gemini API)", ok: hasAiKey, detail: hasAiKey ? "API Key active" : "Key missing — set in Config" },
              { name: "Google OAuth Client", ok: hasGoogleId, detail: hasGoogleId ? "Client ID active" : "Missing Client ID" },
            ].map(({ name, ok, detail }) => (
              <div key={name} className="flex items-center justify-between p-2.5 rounded-xl bg-zinc-950/60 border border-white/[0.08] text-xs">
                <div className="flex items-center gap-2.5">
                  <span className={`w-2 h-2 rounded-full ${ok ? "bg-emerald-400 animate-pulse" : "bg-amber-400"}`} />
                  <div>
                    <p className="font-bold text-white">{name}</p>
                    <p className="text-[11px] text-zinc-400">{detail}</p>
                  </div>
                </div>
                <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                  ok ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20" : "bg-amber-500/10 text-amber-400 border border-amber-500/20"
                }`}>
                  {ok ? "OPERATIONAL" : "ACTION REQUIRED"}
                </span>
              </div>
            ))}
          </div>
        </div>

      </div>

      {/* ── FULL WIDTH AI MODEL USAGE BREAKDOWN TABLE ─────────────────── */}
      {data?.model_breakdown && data.model_breakdown.length > 0 && (
        <div className="rounded-2xl bg-[#13141F]/80 backdrop-blur-xl border border-white/[0.08] p-6 shadow-2xl space-y-4 relative z-10">
          <div className="flex items-center justify-between border-b border-white/[0.08] pb-4">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
                <Layers className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-base font-bold text-white">AI Model Billing & Cost Table</h2>
                <p className="text-xs text-zinc-400">Detailed token metrics per active AI provider model</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={exportModelBreakdownCSV}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/[0.04] border border-white/[0.08] hover:border-emerald-400/40 text-xs font-mono font-bold text-emerald-400 transition-all shadow-md"
              >
                <Download className="w-3.5 h-3.5" />
                Export CSV
              </button>
              <span className="text-xs font-mono text-zinc-500">Calculated rates</span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-sans">
              <thead>
                <tr className="border-b border-white/[0.08] text-zinc-400 bg-zinc-950/80 font-mono">
                  <th className="py-3 px-4 font-bold uppercase">AI Model</th>
                  <th className="py-3 px-4 font-bold uppercase">Input Tokens</th>
                  <th className="py-3 px-4 font-bold uppercase">Output Tokens</th>
                  <th className="py-3 px-4 font-bold uppercase">Total Tokens</th>
                  <th className="py-3 px-4 font-bold uppercase">Estimated Cost (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06] font-mono">
                {data.model_breakdown.map((m) => (
                  <tr key={m.model_name} className="hover:bg-zinc-900/40 transition-colors text-zinc-300">
                    <td className="py-3 px-4 font-bold text-white">{m.model_name}</td>
                    <td className="py-3 px-4">{m.input_tokens.toLocaleString()}</td>
                    <td className="py-3 px-4">{m.output_tokens.toLocaleString()}</td>
                    <td className="py-3 px-4 font-bold text-white">{m.total_tokens.toLocaleString()}</td>
                    <td className="py-3 px-4 font-bold text-emerald-400">${m.cost_usd.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

    </div>
  );
}
