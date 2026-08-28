"use client";

import { useEffect, useState } from "react";
import { api, AppConfig, EnvStatusItem } from "@/lib/api";
import Switch from "@/components/ui/Switch";
import Toast from "@/components/ui/Toast";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { LoadingState } from "@/components/ui/LoadingState";
import {
  ShieldCheck,
  Cpu,
  Crown,
  DollarSign,
  Save,
  Zap,
  Smartphone,
  AlertCircle,
  CheckCircle2,
  Lock,
  Sliders,
  RefreshCw,
} from "lucide-react";

const PROVIDER_OPTIONS = [
  { id: "gemini", name: "Google Gemini AI", models: ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-flash-latest"] },
  { id: "openai", name: "OpenAI GPT-4", models: ["gpt-4o-mini", "gpt-4o"] },
  { id: "deepseek", name: "DeepSeek Engine", models: ["deepseek-chat", "deepseek-reasoner"] },
  { id: "openrouter", name: "OpenRouter / Custom AI", models: ["moonshot-v1-8k", "meta-llama/llama-3.3-70b-instruct"] },
];

export default function ConfigPage() {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [envStatus, setEnvStatus] = useState<EnvStatusItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [savingSection, setSavingSection] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);

  // Operational Form State
  const [admobEnabled, setAdmobEnabled] = useState(true);
  const [bannerId, setBannerId] = useState("");
  const [interstitialId, setInterstitialId] = useState("");
  const [rewardedId, setRewardedId] = useState("");
  const [maxFreeMsgs, setMaxFreeMsgs] = useState(50);
  const [guestAiRepliesLimit, setGuestAiRepliesLimit] = useState(1);
  const [rewardedAdBonusMsgs, setRewardedAdBonusMsgs] = useState(5);
  const [rewardedAdsEnabled, setRewardedAdsEnabled] = useState(true);
  const [vipLimitsEnabled, setVipLimitsEnabled] = useState(false);
  const [vipDailyLimit, setVipDailyLimit] = useState(1000);
  const [maintenanceMode, setMaintenanceMode] = useState(false);
  const [dailyStreakBannerEnabled, setDailyStreakBannerEnabled] = useState(true);

  // AI Emergency Circuit Breaker Controls
  const [aiGenerationEnabled, setAiGenerationEnabled] = useState(true);
  const [globalDailyLimit, setGlobalDailyLimit] = useState(10000);

  // App Release Version Control (Soft & Hard Updates)
  const [minSupportedVersion, setMinSupportedVersion] = useState("1.0.0");
  const [latestVersion, setLatestVersion] = useState("1.0.0");
  const [forceUpdateMessage, setForceUpdateMessage] = useState("A critical update is required to continue using the application.");
  const [playStoreUrl, setPlayStoreUrl] = useState("https://play.google.com/store/apps/details?id=com.lashara.ai");

  // Model Routing
  const [freeProvider, setFreeProvider] = useState("gemini");
  const [freeModel, setFreeModel] = useState("gemini-2.5-flash");
  const [vipProvider, setVipProvider] = useState("gemini");
  const [vipModel, setVipModel] = useState("gemini-2.5-flash");

  const applyConfigToState = (data: AppConfig) => {
    setConfig(data);
    if (data.admob_enabled !== undefined) setAdmobEnabled(data.admob_enabled);
    if (data.ad_banner_unit_id !== undefined) setBannerId(data.ad_banner_unit_id || "");
    if (data.ad_interstitial_unit_id !== undefined) setInterstitialId(data.ad_interstitial_unit_id || "");
    if (data.ad_rewarded_unit_id !== undefined) setRewardedId(data.ad_rewarded_unit_id || "");
    if (data.max_daily_free_messages !== undefined) setMaxFreeMsgs(data.max_daily_free_messages);
    if (data.guest_ai_replies_limit !== undefined) setGuestAiRepliesLimit(data.guest_ai_replies_limit ?? 1);
    if (data.rewarded_ad_bonus_messages !== undefined) setRewardedAdBonusMsgs(data.rewarded_ad_bonus_messages ?? 5);
    if (data.rewarded_ads_enabled !== undefined) setRewardedAdsEnabled(data.rewarded_ads_enabled ?? true);
    if (data.vip_limits_enabled !== undefined) setVipLimitsEnabled(data.vip_limits_enabled ?? false);
    if (data.vip_daily_ai_limit !== undefined) setVipDailyLimit(data.vip_daily_ai_limit ?? 1000);
    if (data.maintenance_mode !== undefined) setMaintenanceMode(data.maintenance_mode);
    if (data.daily_streak_banner_enabled !== undefined) setDailyStreakBannerEnabled(data.daily_streak_banner_enabled ?? true);

    if (data.ai_generation_enabled !== undefined) setAiGenerationEnabled(data.ai_generation_enabled ?? true);
    if (data.global_daily_ai_limit !== undefined) setGlobalDailyLimit(data.global_daily_ai_limit ?? 10000);

    if (data.min_supported_version !== undefined) setMinSupportedVersion(data.min_supported_version || "1.0.0");
    if (data.latest_version !== undefined) setLatestVersion(data.latest_version || "1.0.0");
    if (data.force_update_message !== undefined) setForceUpdateMessage(data.force_update_message || "A critical update is required to continue using the application.");
    if (data.play_store_url !== undefined) setPlayStoreUrl(data.play_store_url || "https://play.google.com/store/apps/details?id=com.lashara.ai");

    if (data.free_user_provider !== undefined) setFreeProvider(data.free_user_provider || "gemini");
    if (data.free_user_model !== undefined) setFreeModel(data.free_user_model || "gemini-2.5-flash");
    if (data.vip_user_provider !== undefined) setVipProvider(data.vip_user_provider || "gemini");
    if (data.vip_user_model !== undefined) setVipModel(data.vip_user_model || "gemini-2.5-flash");
  };

  const fetchConfig = async () => {
    setLoading(true);
    try {
      const [configRes, envRes] = await Promise.allSettled([
        api.get("/admin/config"),
        api.get("/admin/config/env-status"),
      ]);

      if (configRes.status === "fulfilled") {
        applyConfigToState(configRes.value.data);
      }

      if (envRes.status === "fulfilled") {
        setEnvStatus(envRes.value.data.items || []);
      }
    } catch (err) {
      console.error("Failed to fetch app config", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchConfig();
  }, []);

  const savePartialConfig = async (payload: Partial<AppConfig>, sectionName: string) => {
    setSavingSection(sectionName);
    try {
      const res = await api.put("/admin/config", payload);
      applyConfigToState(res.data);
      setToast({ msg: `System Vault: ${sectionName} parameters committed successfully.`, type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || `Failed to update ${sectionName}.`, type: "error" });
    } finally {
      setSavingSection(null);
    }
  };

  const getAvailableModels = (prov: string) => {
    const p = PROVIDER_OPTIONS.find((o) => o.id === prov);
    return p ? p.models : ["gemini-2.5-flash"];
  };

  if (loading) {
    return <LoadingState message="Loading system configuration..." />;
  }

  const isHardUpdateActive = minSupportedVersion !== "1.0.0" && minSupportedVersion === latestVersion;

  return (
    <div className="space-y-6 w-full">
      <PageHeader
        title="Remote Config & Security"
        description="Manage operational parameters, AdMob frequency, app release version constraints, and monitor server environment status."
        eyebrow="System Vault & Command Gateway"
        icon={<ShieldCheck className="w-5 h-5" />}
        actions={
          <Button
            variant="outline"
            size="sm"
            icon={<RefreshCw className="w-3.5 h-3.5" />}
            onClick={fetchConfig}
          >
            Refresh
          </Button>
        }
      />

      <div className="space-y-6 w-full">
        {/* 1. SERVER ENVIRONMENT & SECURITY STATUS INSPECTOR */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl relative overflow-hidden">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Server Environment & Security Status Inspector
                </h2>
                <p className="text-xs text-zinc-400">
                  Read-only status inspector for server credentials loaded from <code className="text-emerald-400 font-bold">.env</code> or Docker environment variables.
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-300">
              <Lock className="w-3.5 h-3.5 text-emerald-400" />
              <span>[SECURITY ENFORCED: NO HTTP SECRET WRITES]</span>
            </div>
          </div>

          {/* Security Notice Callout */}
          <div className="p-4 rounded-xl bg-emerald-950/30 border border-emerald-500/20 flex items-start gap-3">
            <ShieldCheck className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
            <div className="text-xs text-zinc-300 space-y-1">
              <span className="font-bold text-emerald-400 block font-mono">ENHANCED SECURITY ARCHITECTURE</span>
              <p className="text-zinc-400">
                To prevent web security vulnerabilities and credential leakage, API keys, JWT secrets, and database credentials are managed strictly on the server via <code className="text-emerald-400 font-mono font-bold">.env</code> or Docker environment variables. Admin Panel web requests cannot mutate environment secrets.
              </p>
            </div>
          </div>

          {/* Environment Status Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {envStatus.map((item) => (
              <div key={item.key} className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-2 relative">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-zinc-500">{item.category}</span>
                  {item.is_configured ? (
                    <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" /> Configured
                    </span>
                  ) : (
                    <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" /> Not Set
                    </span>
                  )}
                </div>
                <div className="font-bold text-white text-sm font-mono">{item.name}</div>
                <p className="text-xs text-zinc-400">{item.description}</p>
                <div className="text-[11px] font-mono text-zinc-500 pt-2 border-t border-zinc-900/80 flex items-center justify-between flex-wrap gap-1">
                  <span>KEY: <code className="text-zinc-300 font-bold">{item.key}</code></span>
                  <span className={item.details?.includes("Supabase") ? "text-emerald-400 font-semibold" : "text-zinc-400"}>
                    {item.details || (item.is_configured ? ".env / Docker" : "Optional")}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 2. PLAY STORE APP VERSIONING & UPDATE MANAGEMENT */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl relative overflow-hidden group">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                <Smartphone className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  App Release & Version Enforcement
                </h2>
                <p className="text-xs text-zinc-400">
                  Enforce client version constraints on launch (Soft optional alert vs Hard mandatory block).
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3 self-end md:self-auto">
              {isHardUpdateActive ? (
                <span className="px-3 py-1 rounded-lg text-xs font-mono font-bold bg-rose-500/20 text-rose-400 border border-rose-500/40 flex items-center gap-1.5 animate-pulse">
                  <AlertCircle className="w-3.5 h-3.5" /> [MODE: MANDATORY HARD UPDATE]
                </span>
              ) : (
                <span className="px-3 py-1 rounded-lg text-xs font-mono font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> [MODE: SOFT OPTIONAL UPDATE]
                </span>
              )}
            <Button
              variant="primary"
              size="sm"
              loading={savingSection === "Version Control"}
              icon={<Save className="w-3.5 h-3.5" />}
              onClick={() =>
                savePartialConfig(
                  {
                    min_supported_version: minSupportedVersion,
                    latest_version: latestVersion,
                    force_update_message: forceUpdateMessage,
                    play_store_url: playStoreUrl,
                  },
                  "Version Control"
                )
              }
            >
              {savingSection === "Version Control" ? "Saving..." : "Save Version Control"}
            </Button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Latest Released APK Version</label>
              <input
                type="text"
                value={latestVersion}
                onChange={(e) => setLatestVersion(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-700 text-white font-mono text-sm focus:border-cyan-500 outline-none"
                placeholder="1.2.0"
              />
              <span className="text-[11px] text-zinc-500 block">Version tag currently active in Google Play Store.</span>
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Minimum Supported Client Version</label>
              <input
                type="text"
                value={minSupportedVersion}
                onChange={(e) => setMinSupportedVersion(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-700 text-white font-mono text-sm focus:border-cyan-500 outline-none"
                placeholder="1.0.0"
              />
              <span className="text-[11px] text-zinc-500 block">Clients below this version will be hard-blocked with mandatory update prompt.</span>
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5 md:col-span-2">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Update Prompt Message</label>
              <input
                type="text"
                value={forceUpdateMessage}
                onChange={(e) => setForceUpdateMessage(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-700 text-white text-sm focus:border-cyan-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5 md:col-span-2">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Google Play Store URL</label>
              <input
                type="text"
                value={playStoreUrl}
                onChange={(e) => setPlayStoreUrl(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-700 text-white font-mono text-sm focus:border-cyan-500 outline-none"
              />
            </div>
          </div>
        </div>

        {/* 3. DYNAMIC MULTI-PROVIDER AI MODEL ROUTING */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
                <Sliders className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Multi-Provider Model Routing Gateway
                </h2>
                <p className="text-xs text-zinc-400">
                  Route Free vs VIP users to different AI engines and models in real-time.
                </p>
              </div>
            </div>

            <Button
              variant="primary"
              size="sm"
              loading={savingSection === "Model Routing"}
              icon={<Save className="w-3.5 h-3.5" />}
              onClick={() =>
                savePartialConfig(
                  {
                    free_user_provider: freeProvider,
                    free_user_model: freeModel,
                    vip_user_provider: vipProvider,
                    vip_user_model: vipModel,
                  },
                  "Model Routing"
                )
              }
            >
              {savingSection === "Model Routing" ? "Saving..." : "Save Model Routes"}
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Free Tier */}
            <div className="p-5 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-4">
              <div className="flex items-center gap-2 text-amber-400 font-bold font-mono text-xs uppercase tracking-wider pb-2 border-b border-zinc-900">
                <Cpu className="w-4 h-4" /> Free User Route
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-zinc-400">Active Provider</label>
                <select
                  value={freeProvider}
                  onChange={(e) => {
                    const p = e.target.value;
                    setFreeProvider(p);
                    setFreeModel(getAvailableModels(p)[0]);
                  }}
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white font-mono text-xs outline-none focus:border-amber-500"
                >
                  {PROVIDER_OPTIONS.map((o) => (
                    <option key={o.id} value={o.id}>{o.name}</option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-zinc-400">Model</label>
                <select
                  value={freeModel}
                  onChange={(e) => setFreeModel(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white font-mono text-xs outline-none focus:border-amber-500"
                >
                  {getAvailableModels(freeProvider).map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </div>
            </div>

            {/* VIP Tier */}
            <div className="p-5 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-4">
              <div className="flex items-center gap-2 text-violet-400 font-bold font-mono text-xs uppercase tracking-wider pb-2 border-b border-zinc-900">
                <Crown className="w-4 h-4" /> VIP Subscriber Route
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-zinc-400">Active Provider</label>
                <select
                  value={vipProvider}
                  onChange={(e) => {
                    const p = e.target.value;
                    setVipProvider(p);
                    setVipModel(getAvailableModels(p)[0]);
                  }}
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white font-mono text-xs outline-none focus:border-violet-500"
                >
                  {PROVIDER_OPTIONS.map((o) => (
                    <option key={o.id} value={o.id}>{o.name}</option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-zinc-400">Model</label>
                <select
                  value={vipModel}
                  onChange={(e) => setVipModel(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white font-mono text-xs outline-none focus:border-violet-500"
                >
                  {getAvailableModels(vipProvider).map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>
        </div>

        {/* 4. EMERGENCY CIRCUIT BREAKER & COST PROTECTION */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl relative">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20">
                <Zap className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Emergency Circuit Breaker & Platform Limits
                </h2>
                <p className="text-xs text-zinc-400">
                  Halt platform-wide AI requests or enforce daily global token/message thresholds.
                </p>
              </div>
            </div>

            <Button
              variant="primary"
              size="sm"
              loading={savingSection === "System Protection"}
              icon={<Save className="w-3.5 h-3.5" />}
              onClick={() =>
                savePartialConfig(
                  {
                    ai_generation_enabled: aiGenerationEnabled,
                    global_daily_ai_limit: Number(globalDailyLimit),
                    maintenance_mode: maintenanceMode,
                    max_daily_free_messages: Number(maxFreeMsgs),
                    guest_ai_replies_limit: Number(guestAiRepliesLimit),
                    rewarded_ad_bonus_messages: Number(rewardedAdBonusMsgs),
                    rewarded_ads_enabled: rewardedAdsEnabled,
                    vip_limits_enabled: vipLimitsEnabled,
                    vip_daily_ai_limit: Number(vipDailyLimit),
                    daily_streak_banner_enabled: dailyStreakBannerEnabled,
                  },
                  "System Protection"
                )
              }
            >
              {savingSection === "System Protection" ? "Saving..." : "Save Protection"}
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="flex items-center justify-between p-4 rounded-xl bg-zinc-950/80 border border-zinc-800">
              <div>
                <span className="font-bold text-white block flex items-center gap-2 font-mono text-sm">
                  <span>AI Generation Gateway</span>
                  {aiGenerationEnabled ? (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                      [STATUS: ONLINE]
                    </span>
                  ) : (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-rose-500/20 text-rose-400 border border-rose-500/40 animate-pulse">
                      [STATUS: PAUSED]
                    </span>
                  )}
                </span>
                <span className="text-xs text-zinc-400">Toggle ON to route AI requests, OFF to immediately return HTTP 503.</span>
              </div>
              <Switch checked={aiGenerationEnabled} onChange={setAiGenerationEnabled} />
            </div>

            <div className="flex items-center justify-between p-4 rounded-xl bg-zinc-950/80 border border-zinc-800">
              <div>
                <span className="font-bold text-white block flex items-center gap-2 font-mono text-sm">
                  <span>Maintenance Mode</span>
                  {maintenanceMode ? (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-rose-500/20 text-rose-400 border border-rose-500/40">
                      [ACTIVE]
                    </span>
                  ) : (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                      [NORMAL]
                    </span>
                  )}
                </span>
                <span className="text-xs text-zinc-400">Puts app into maintenance state with friendly user prompt.</span>
              </div>
              <Switch checked={maintenanceMode} onChange={setMaintenanceMode} />
            </div>

            {/* Daily Streak Banner Master Toggle */}
            <div className="flex items-center justify-between p-4 rounded-xl bg-zinc-950/80 border border-zinc-800">
              <div>
                <span className="font-bold text-white block flex items-center gap-2 font-mono text-sm">
                  <span>Daily Streak Banner & Milestone Bonuses</span>
                  {dailyStreakBannerEnabled ? (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30">
                      [SHOWN]
                    </span>
                  ) : (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-zinc-500/20 text-zinc-400 border border-zinc-500/30">
                      [HIDDEN]
                    </span>
                  )}
                </span>
                <span className="text-xs text-zinc-400">Controls whether the login streak retention banner appears on the user's home screen.</span>
              </div>
              <Switch checked={dailyStreakBannerEnabled} onChange={setDailyStreakBannerEnabled} />
            </div>

            {/* Rewarded Ads Master Toggle */}
            <div className="flex items-center justify-between p-4 rounded-xl bg-zinc-950/80 border border-zinc-800">
              <div>
                <span className="font-bold text-white block flex items-center gap-2 font-mono text-sm">
                  <span>Rewarded Ads Bonus Quota</span>
                  {rewardedAdsEnabled ? (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                      [ENABLED]
                    </span>
                  ) : (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30">
                      [DISABLED]
                    </span>
                  )}
                </span>
                <span className="text-xs text-zinc-400">Allows free users to watch Rewarded Ads to extend daily message quota.</span>
              </div>
              <Switch checked={rewardedAdsEnabled} onChange={setRewardedAdsEnabled} />
            </div>

            {/* VIP Limit Enforcement Toggle */}
            <div className="flex items-center justify-between p-4 rounded-xl bg-zinc-950/80 border border-zinc-800">
              <div>
                <span className="font-bold text-white block flex items-center gap-2 font-mono text-sm">
                  <span>VIP Daily Quota Cap</span>
                  {vipLimitsEnabled ? (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30">
                      [LIMITED]
                    </span>
                  ) : (
                    <span className="px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold bg-violet-500/20 text-violet-400 border border-violet-500/30">
                      [UNLIMITED]
                    </span>
                  )}
                </span>
                <span className="text-xs text-zinc-400">Enforces daily AI message cap for VIP subscribers if enabled.</span>
              </div>
              <Switch checked={vipLimitsEnabled} onChange={setVipLimitsEnabled} />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Max Daily Free Messages Per User</label>
              <input
                type="number"
                value={maxFreeMsgs}
                onChange={(e) => setMaxFreeMsgs(Number(e.target.value))}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white font-mono text-sm font-bold focus:border-rose-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-amber-400 uppercase tracking-wider font-mono">Guest Trial AI Message Limit</label>
              <input
                type="number"
                min="0"
                value={guestAiRepliesLimit}
                onChange={(e) => setGuestAiRepliesLimit(Number(e.target.value))}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-amber-400 font-mono text-sm font-bold focus:border-amber-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Rewarded Ad Bonus (+Messages Per View)</label>
              <input
                type="number"
                value={rewardedAdBonusMsgs}
                onChange={(e) => setRewardedAdBonusMsgs(Number(e.target.value))}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-emerald-400 font-mono text-sm font-bold focus:border-emerald-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Global Daily AI Message Threshold</label>
              <input
                type="number"
                value={globalDailyLimit}
                onChange={(e) => setGlobalDailyLimit(Number(e.target.value))}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white font-mono text-sm font-bold focus:border-rose-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">VIP User Daily Message Cap (If Active)</label>
              <input
                type="number"
                value={vipDailyLimit}
                onChange={(e) => setVipDailyLimit(Number(e.target.value))}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-violet-400 font-mono text-sm font-bold focus:border-violet-500 outline-none"
                disabled={!vipLimitsEnabled}
              />
            </div>
          </div>
        </div>

        {/* 5. ADMOB MONETIZATION PROTOCOLS */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                <DollarSign className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Google AdMob Monetization Protocols
                </h2>
                <p className="text-xs text-zinc-400">
                  Remote AdMob ad unit IDs and master monetization toggle for mobile applications.
                </p>
              </div>
            </div>

            <Button
              variant="primary"
              size="sm"
              loading={savingSection === "AdMob Monetization"}
              icon={<Save className="w-3.5 h-3.5" />}
              onClick={() =>
                savePartialConfig(
                  {
                    admob_enabled: admobEnabled,
                    ad_banner_unit_id: bannerId,
                    ad_interstitial_unit_id: interstitialId,
                    ad_rewarded_unit_id: rewardedId,
                  },
                  "AdMob Monetization"
                )
              }
            >
              {savingSection === "AdMob Monetization" ? "Saving..." : "Save AdMob Config"}
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="flex items-center justify-between p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 md:col-span-2">
              <div>
                <span className="font-bold text-white block font-mono text-sm">AdMob SDK Master Switch</span>
                <span className="text-xs text-zinc-400">Enables or disables all banner, interstitial, and rewarded ad placements globally.</span>
              </div>
              <Switch checked={admobEnabled} onChange={setAdmobEnabled} />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Banner Ad Unit ID</label>
              <input
                type="text"
                value={bannerId}
                onChange={(e) => setBannerId(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-emerald-500 outline-none"
                placeholder="ca-app-pub-..."
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Interstitial Ad Unit ID</label>
              <input
                type="text"
                value={interstitialId}
                onChange={(e) => setInterstitialId(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-emerald-500 outline-none"
                placeholder="ca-app-pub-..."
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5 md:col-span-2">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Rewarded Ad Unit ID</label>
              <input
                type="text"
                value={rewardedId}
                onChange={(e) => setRewardedId(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-emerald-500 outline-none"
                placeholder="ca-app-pub-..."
              />
            </div>
          </div>
        </div>
      </div>

      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
}

