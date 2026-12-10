"use client";

import { useEffect, useState } from "react";
import { api, aiKeysApi, AppConfig, AIKeyConfig, EnvStatusItem } from "@/lib/api";
import Switch from "@/components/ui/Switch";
import Toast from "@/components/ui/Toast";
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
  Layers,
  Sparkles,
  Users,
  Flame,
  Key,
  Plus,
  Trash2,
  Edit3,
  Check,
  X,
  MessageSquareText,
} from "lucide-react";

const PROVIDER_OPTIONS = [
  { id: "gemini", name: "Google Gemini AI", models: ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-2.5-pro"] },
  { id: "openai", name: "OpenAI GPT-4", models: ["gpt-4o-mini", "gpt-4o"] },
  { id: "deepseek", name: "DeepSeek Engine", models: ["deepseek-chat", "deepseek-reasoner"] },
  { id: "openrouter", name: "OpenRouter / Custom AI", models: ["moonshot-v1-8k", "meta-llama/llama-3.3-70b-instruct"] },
];

const CONFIG_TABS = [
  { id: "all", label: "All Settings", icon: Layers },
  { id: "security", label: "Environment & Vault", icon: ShieldCheck },
  { id: "version", label: "App Version Control", icon: Smartphone },
  { id: "routing", label: "AI Model Routing & Keys", icon: Sliders },
  { id: "preamble", label: "AI Roleplay Preamble", icon: MessageSquareText },
  { id: "protection", label: "Limits & Circuit Breaker", icon: Zap },
  { id: "guest", label: "Guest & Retention", icon: Sparkles },
  { id: "admob", label: "AdMob Monetization", icon: DollarSign },
];

export default function ConfigPage() {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [envStatus, setEnvStatus] = useState<EnvStatusItem[]>([]);
  const [aiKeys, setAiKeys] = useState<AIKeyConfig[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("all");
  const [savingSection, setSavingSection] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);

  // Operational Form State
  const [admobEnabled, setAdmobEnabled] = useState(true);
  const [bannerId, setBannerId] = useState("");
  const [interstitialId, setInterstitialId] = useState("");
  const [rewardedId, setRewardedId] = useState("");
  const [interstitialAdFrequency, setInterstitialAdFrequency] = useState(10);
  const [maxFreeMsgs, setMaxFreeMsgs] = useState(50);
  const [guestExperienceEnabled, setGuestExperienceEnabled] = useState(true);
  const [guestAiRepliesLimit, setGuestAiRepliesLimit] = useState(1);
  const [guestAvatarUrl, setGuestAvatarUrl] = useState("");
  const [rewardedAdBonusMsgs, setRewardedAdBonusMsgs] = useState(5);
  const [rewardedAdsEnabled, setRewardedAdsEnabled] = useState(true);
  const [vipLimitsEnabled, setVipLimitsEnabled] = useState(false);
  const [vipDailyLimit, setVipDailyLimit] = useState(1000);
  const [maintenanceMode, setMaintenanceMode] = useState(false);
  const [dailyStreakBannerEnabled, setDailyStreakBannerEnabled] = useState(true);

  // AI Emergency Circuit Breaker & Roleplay Preamble Controls
  const [aiGenerationEnabled, setAiGenerationEnabled] = useState(true);
  const [aiSystemPromptPreamble, setAiSystemPromptPreamble] = useState("");
  const [globalDailyLimit, setGlobalDailyLimit] = useState(10000);

  // App Release Version Control
  const [minSupportedVersion, setMinSupportedVersion] = useState("1.0.0");
  const [latestVersion, setLatestVersion] = useState("1.0.0");
  const [forceUpdateMessage, setForceUpdateMessage] = useState("A critical update is required to continue using the application.");
  const [playStoreUrl, setPlayStoreUrl] = useState("https://play.google.com/store/apps/details?id=com.lashara.ai");

  // Model Routing & Dynamic Keys
  const [freeProvider, setFreeProvider] = useState("gemini");
  const [freeModel, setFreeModel] = useState("gemini-3.1-flash-lite");
  const [freeAiKeyId, setFreeAiKeyId] = useState<number | null>(null);
  const [vipProvider, setVipProvider] = useState("gemini");
  const [vipModel, setVipModel] = useState("gemini-3.1-flash-lite");
  const [vipAiKeyId, setVipAiKeyId] = useState<number | null>(null);

  // AI Key Modal State
  const [showKeyModal, setShowKeyModal] = useState(false);
  const [editingKeyId, setEditingKeyId] = useState<number | null>(null);
  const [keyName, setKeyName] = useState("");
  const [keyProvider, setKeyProvider] = useState("gemini");
  const [keyModelName, setKeyModelName] = useState("gemini-3.1-flash-lite");
  const [keyApiKey, setKeyApiKey] = useState("");
  const [keyInputPrice, setKeyInputPrice] = useState("");
  const [keyOutputPrice, setKeyOutputPrice] = useState("");
  const [keyIsActive, setKeyIsActive] = useState(true);
  const [savingKey, setSavingKey] = useState(false);
  const [deletingKeyId, setDeletingKeyId] = useState<number | null>(null);

  const applyConfigToState = (data: AppConfig) => {
    setConfig(data);
    if (data.admob_enabled !== undefined) setAdmobEnabled(data.admob_enabled);
    if (data.ad_banner_unit_id !== undefined) setBannerId(data.ad_banner_unit_id || "");
    if (data.ad_interstitial_unit_id !== undefined) setInterstitialId(data.ad_interstitial_unit_id || "");
    if (data.ad_rewarded_unit_id !== undefined) setRewardedId(data.ad_rewarded_unit_id || "");
    if (data.interstitial_ad_frequency !== undefined) setInterstitialAdFrequency(data.interstitial_ad_frequency ?? 10);
    if (data.max_daily_free_messages !== undefined) setMaxFreeMsgs(data.max_daily_free_messages);
    if (data.guest_experience_enabled !== undefined) setGuestExperienceEnabled(data.guest_experience_enabled ?? true);
    if (data.guest_ai_replies_limit !== undefined) setGuestAiRepliesLimit(data.guest_ai_replies_limit ?? 1);
    if (data.guest_avatar_url !== undefined) setGuestAvatarUrl(data.guest_avatar_url || "");
    if (data.rewarded_ad_bonus_messages !== undefined) setRewardedAdBonusMsgs(data.rewarded_ad_bonus_messages ?? 5);
    if (data.rewarded_ads_enabled !== undefined) setRewardedAdsEnabled(data.rewarded_ads_enabled ?? true);
    if (data.vip_limits_enabled !== undefined) setVipLimitsEnabled(data.vip_limits_enabled ?? false);
    if (data.vip_daily_ai_limit !== undefined) setVipDailyLimit(data.vip_daily_ai_limit ?? 1000);
    if (data.maintenance_mode !== undefined) setMaintenanceMode(data.maintenance_mode);
    if (data.daily_streak_banner_enabled !== undefined) setDailyStreakBannerEnabled(data.daily_streak_banner_enabled ?? true);

    if (data.ai_generation_enabled !== undefined) setAiGenerationEnabled(data.ai_generation_enabled ?? true);
    if (data.ai_system_prompt_preamble !== undefined) setAiSystemPromptPreamble(data.ai_system_prompt_preamble || "");
    if (data.global_daily_ai_limit !== undefined) setGlobalDailyLimit(data.global_daily_ai_limit ?? 10000);

    if (data.min_supported_version !== undefined) setMinSupportedVersion(data.min_supported_version || "1.0.0");
    if (data.latest_version !== undefined) setLatestVersion(data.latest_version || "1.0.0");
    if (data.force_update_message !== undefined) setForceUpdateMessage(data.force_update_message || "A critical update is required to continue using the application.");
    if (data.play_store_url !== undefined) setPlayStoreUrl(data.play_store_url || "https://play.google.com/store/apps/details?id=com.lashara.ai");

    if (data.free_user_provider !== undefined) setFreeProvider(data.free_user_provider || "gemini");
    if (data.free_user_model !== undefined) setFreeModel(data.free_user_model || "gemini-3.1-flash-lite");
    if (data.free_ai_key_id !== undefined) setFreeAiKeyId(data.free_ai_key_id);

    if (data.vip_user_provider !== undefined) setVipProvider(data.vip_user_provider || "gemini");
    if (data.vip_user_model !== undefined) setVipModel(data.vip_user_model || "gemini-3.1-flash-lite");
    if (data.vip_ai_key_id !== undefined) setVipAiKeyId(data.vip_ai_key_id);
  };

  const fetchConfig = async () => {
    setLoading(true);
    try {
      const [configRes, envRes, keysRes] = await Promise.allSettled([
        api.get("/admin/config"),
        api.get("/admin/config/env-status"),
        aiKeysApi.list(),
      ]);

      if (configRes.status === "fulfilled") {
        applyConfigToState(configRes.value.data);
      }

      if (envRes.status === "fulfilled") {
        setEnvStatus(envRes.value.data.items || []);
      }

      if (keysRes.status === "fulfilled") {
        setAiKeys(keysRes.value.data || []);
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
      setToast({ msg: `${sectionName} parameters committed successfully.`, type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || `Failed to update ${sectionName}.`, type: "error" });
    } finally {
      setSavingSection(null);
    }
  };

  const handleSaveAllConfig = async () => {
    const fullPayload: Partial<AppConfig> = {
      admob_enabled: admobEnabled,
      ad_banner_unit_id: bannerId,
      ad_interstitial_unit_id: interstitialId,
      ad_rewarded_unit_id: rewardedId,
      interstitial_ad_frequency: Number(interstitialAdFrequency),
      max_daily_free_messages: Number(maxFreeMsgs),
      guest_experience_enabled: guestExperienceEnabled,
      guest_ai_replies_limit: Number(guestAiRepliesLimit),
      guest_avatar_url: guestAvatarUrl.trim() ? guestAvatarUrl.trim() : null,
      rewarded_ad_bonus_messages: Number(rewardedAdBonusMsgs),
      rewarded_ads_enabled: rewardedAdsEnabled,
      vip_limits_enabled: vipLimitsEnabled,
      vip_daily_ai_limit: Number(vipDailyLimit),
      maintenance_mode: maintenanceMode,
      daily_streak_banner_enabled: dailyStreakBannerEnabled,
      ai_generation_enabled: aiGenerationEnabled,
      global_daily_ai_limit: Number(globalDailyLimit),
      min_supported_version: minSupportedVersion,
      latest_version: latestVersion,
      force_update_message: forceUpdateMessage,
      play_store_url: playStoreUrl,
      free_user_provider: freeProvider,
      free_user_model: freeModel,
      free_ai_key_id: freeAiKeyId,
      vip_user_provider: vipProvider,
      vip_user_model: vipModel,
      vip_ai_key_id: vipAiKeyId,
    };
    await savePartialConfig(fullPayload, "All Remote Configuration");
  };

  const openAddKeyModal = () => {
    setEditingKeyId(null);
    setKeyName("");
    setKeyProvider("gemini");
    setKeyModelName("gemini-3.1-flash-lite");
    setKeyApiKey("");
    setKeyInputPrice("");
    setKeyOutputPrice("");
    setKeyIsActive(true);
    setShowKeyModal(true);
  };

  const openEditKeyModal = (k: AIKeyConfig) => {
    setEditingKeyId(k.id);
    setKeyName(k.name);
    setKeyProvider(k.provider);
    setKeyModelName(k.model_name);
    setKeyApiKey("");
    setKeyInputPrice(k.input_price_per_1m != null ? String(k.input_price_per_1m) : "");
    setKeyOutputPrice(k.output_price_per_1m != null ? String(k.output_price_per_1m) : "");
    setKeyIsActive(k.is_active);
    setShowKeyModal(true);
  };

  const handleSaveKey = async () => {
    if (!keyName.trim()) {
      setToast({ msg: "Please enter a key label name.", type: "error" });
      return;
    }
    if (!keyModelName.trim()) {
      setToast({ msg: "Please enter a target model name.", type: "error" });
      return;
    }
    if (!editingKeyId && !keyApiKey.trim()) {
      setToast({ msg: "Please enter the API key.", type: "error" });
      return;
    }

    const inPriceVal = keyInputPrice.trim() !== "" ? Number(keyInputPrice.trim()) : null;
    const outPriceVal = keyOutputPrice.trim() !== "" ? Number(keyOutputPrice.trim()) : null;

    setSavingKey(true);
    try {
      if (editingKeyId) {
        await aiKeysApi.update(editingKeyId, {
          name: keyName.trim(),
          provider: keyProvider,
          model_name: keyModelName.trim(),
          is_active: keyIsActive,
          input_price_per_1m: inPriceVal,
          output_price_per_1m: outPriceVal,
          ...(keyApiKey.trim() ? { api_key: keyApiKey.trim() } : {}),
        });
        setToast({ msg: `AI key '${keyName}' updated successfully.`, type: "success" });
      } else {
        await aiKeysApi.create({
          name: keyName.trim(),
          provider: keyProvider,
          model_name: keyModelName.trim(),
          api_key: keyApiKey.trim(),
          is_active: keyIsActive,
          input_price_per_1m: inPriceVal,
          output_price_per_1m: outPriceVal,
        });
        setToast({ msg: `AI key '${keyName}' registered successfully.`, type: "success" });
      }
      setShowKeyModal(false);
      // Refresh keys list
      const keysRes = await aiKeysApi.list();
      setAiKeys(keysRes.data || []);
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to save AI key.", type: "error" });
    } finally {
      setSavingKey(false);
    }
  };

  const handleDeleteKey = async (id: number, name: string) => {
    if (!confirm(`Are you sure you want to delete AI key '${name}'? This will unbind it from any active user tier.`)) {
      return;
    }
    setDeletingKeyId(id);
    try {
      await aiKeysApi.delete(id);
      setToast({ msg: `AI key '${name}' deleted successfully.`, type: "success" });
      const [configRes, keysRes] = await Promise.all([api.get("/admin/config"), aiKeysApi.list()]);
      applyConfigToState(configRes.data);
      setAiKeys(keysRes.data || []);
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to delete AI key.", type: "error" });
    } finally {
      setDeletingKeyId(null);
    }
  };

  const handleToggleKeyActive = async (key: AIKeyConfig) => {
    try {
      await aiKeysApi.update(key.id, { is_active: !key.is_active });
      const keysRes = await aiKeysApi.list();
      setAiKeys(keysRes.data || []);
      setToast({ msg: `Key '${key.name}' ${!key.is_active ? "activated" : "deactivated"}.`, type: "success" });
    } catch (err: any) {
      setToast({ msg: "Failed to toggle key status.", type: "error" });
    }
  };

  const getAvailableModels = (prov: string) => {
    const p = PROVIDER_OPTIONS.find((o) => o.id === prov);
    return p ? p.models : ["gemini-2.5-flash"];
  };

  const isHardUpdateActive = minSupportedVersion !== "1.0.0" && minSupportedVersion === latestVersion;

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Header ───────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Remote Config & Security
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              System Command Gateway
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Manage operational parameters, streak bonuses, AdMob units, version constraints, model routing, and environment health.
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <button
            onClick={fetchConfig}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-500" : ""}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={handleSaveAllConfig}
            disabled={Boolean(savingSection)}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
          >
            <Save className="w-3.5 h-3.5" />
            <span>{savingSection === "All Remote Configuration" ? "Saving All..." : "Save All Configuration"}</span>
          </button>
        </div>
      </div>

      {/* ─── Top Shimmer Loading Progress Bar ─────────────────────────── */}
      {(loading || savingSection) && (
        <div className="w-full h-1 bg-indigo-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-indigo-500 shimmer w-full" />
        </div>
      )}

      {/* ─── Category Navigation Tabs ──────────────────────────────────── */}
      <div className="flex items-center gap-1.5 p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] overflow-x-auto">
        {CONFIG_TABS.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium whitespace-nowrap transition-all ${
                isActive
                  ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                  : "text-[var(--muted)] hover:text-[var(--foreground)]"
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${isActive ? "text-indigo-500" : ""}`} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* ─── Skeleton on Cold Load ────────────────────────────────────── */}
      {loading && !config ? (
        <div className="space-y-6">
          <div className="h-48 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
          <div className="h-64 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
        </div>
      ) : (
        <div className="space-y-6">
          {/* 1. SERVER ENVIRONMENT & SECURITY STATUS INSPECTOR */}
          {(activeTab === "all" || activeTab === "security") && (
            <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                    <ShieldCheck className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-sm md:text-base font-bold text-[var(--foreground)] flex items-center gap-2">
                      Server Environment & Security Status
                    </h2>
                    <p className="text-xs text-[var(--muted)]">
                      Read-only status inspector for server credentials loaded from <code className="text-emerald-500 font-mono">.env</code> or Docker environment variables.
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs font-mono text-[var(--muted)]">
                  <Lock className="w-3.5 h-3.5 text-emerald-500" />
                  <span>[NO HTTP SECRET WRITES]</span>
                </div>
              </div>

              {/* Security Architecture Callout */}
              <div className="p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/20 flex items-start gap-3">
                <ShieldCheck className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                <div className="text-xs text-[var(--muted)] space-y-1">
                  <span className="font-bold text-emerald-600 dark:text-emerald-400 block">ENHANCED SECURITY ARCHITECTURE</span>
                  <p>
                    To prevent web security vulnerabilities and credential leakage, API keys, JWT secrets, and database credentials are managed strictly on the server via <code className="text-emerald-600 dark:text-emerald-400 font-mono">.env</code> or container environment variables.
                  </p>
                </div>
              </div>

              {/* Environment Status Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
                {envStatus.map((item) => (
                  <div key={item.key} className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-2 relative">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--muted)]">{item.category}</span>
                      {item.is_configured ? (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 flex items-center gap-1">
                          <CheckCircle2 className="w-3 h-3" /> Configured
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 flex items-center gap-1">
                          <AlertCircle className="w-3 h-3" /> Not Set
                        </span>
                      )}
                    </div>
                    <div className="font-bold text-[var(--foreground)] text-xs font-mono">{item.name}</div>
                    <p className="text-[11px] text-[var(--muted)]">{item.description}</p>
                    <div className="text-[10px] font-mono text-[var(--muted-soft)] pt-2 border-t border-[var(--border)] flex items-center justify-between flex-wrap gap-1">
                      <span>KEY: <code className="text-[var(--foreground)] font-bold">{item.key}</code></span>
                      <span className={item.details?.includes("Supabase") ? "text-emerald-500 font-semibold" : "text-[var(--muted)]"}>
                        {item.details || (item.is_configured ? ".env / Docker" : "Optional")}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 2. PLAY STORE APP VERSIONING & UPDATE MANAGEMENT */}
          {(activeTab === "all" || activeTab === "version") && (
            <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/20">
                    <Smartphone className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-sm md:text-base font-bold text-[var(--foreground)] flex items-center gap-2">
                      App Release & Version Enforcement
                    </h2>
                    <p className="text-xs text-[var(--muted)]">
                      Enforce client version constraints on launch (Soft optional alert vs Hard mandatory block).
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3 flex-wrap">
                  {isHardUpdateActive ? (
                    <span className="px-2.5 py-1 rounded-lg text-xs font-mono font-bold bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 flex items-center gap-1.5 animate-pulse">
                      <AlertCircle className="w-3.5 h-3.5" /> [MANDATORY HARD UPDATE]
                    </span>
                  ) : (
                    <span className="px-2.5 py-1 rounded-lg text-xs font-mono font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5" /> [SOFT OPTIONAL UPDATE]
                    </span>
                  )}

                  <button
                    disabled={savingSection === "Version Control"}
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
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
                  >
                    <Save className="w-3.5 h-3.5" />
                    <span>{savingSection === "Version Control" ? "Saving..." : "Save Version Policy"}</span>
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Latest Released APK Version</label>
                  <input
                    type="text"
                    value={latestVersion}
                    onChange={(e) => setLatestVersion(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-cyan-500 outline-none"
                    placeholder="1.2.0"
                  />
                  <span className="text-[11px] text-[var(--muted-soft)] block">Active version tag in Google Play Store.</span>
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Minimum Supported Client Version</label>
                  <input
                    type="text"
                    value={minSupportedVersion}
                    onChange={(e) => setMinSupportedVersion(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-cyan-500 outline-none"
                    placeholder="1.0.0"
                  />
                  <span className="text-[11px] text-[var(--muted-soft)] block">Clients below this version are hard-blocked on startup.</span>
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5 md:col-span-2">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Update Prompt Message</label>
                  <input
                    type="text"
                    value={forceUpdateMessage}
                    onChange={(e) => setForceUpdateMessage(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs focus:border-cyan-500 outline-none"
                  />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5 md:col-span-2">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Google Play Store URL</label>
                  <input
                    type="text"
                    value={playStoreUrl}
                    onChange={(e) => setPlayStoreUrl(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-cyan-500 outline-none"
                  />
                </div>
              </div>
            </div>
          )}

          {/* 3. DYNAMIC MULTI-PROVIDER AI MODEL ROUTING & KEY VAULT */}
          {(activeTab === "all" || activeTab === "routing") && (
            <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-6 shadow-xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                    <Sliders className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-sm md:text-base font-bold text-[var(--foreground)] flex items-center gap-2">
                      Multi-Provider AI Keys & Model Routing Gateway
                    </h2>
                    <p className="text-xs text-[var(--muted)]">
                      Register custom API keys with specific model identifiers and dynamically route Free vs VIP tiers.
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2.5">
                  <button
                    onClick={openAddKeyModal}
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs transition-all"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Add AI API Key</span>
                  </button>

                  <button
                    disabled={savingSection === "Model Routing"}
                    onClick={() =>
                      savePartialConfig(
                        {
                          free_user_provider: freeProvider,
                          free_user_model: freeModel,
                          free_ai_key_id: freeAiKeyId,
                          vip_user_provider: vipProvider,
                          vip_user_model: vipModel,
                          vip_ai_key_id: vipAiKeyId,
                        },
                        "Model Routing"
                      )
                    }
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[var(--surface-input)] hover:bg-[var(--surface-elevated)] text-[var(--foreground)] border border-[var(--border)] text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
                  >
                    <Save className="w-3.5 h-3.5 text-indigo-500" />
                    <span>{savingSection === "Model Routing" ? "Saving..." : "Save Route Assignments"}</span>
                  </button>
                </div>
              </div>

              {/* ── Registered API Keys Catalog ─────────────────────────── */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs font-bold text-[var(--foreground)] uppercase tracking-wider">
                    <Key className="w-4 h-4 text-indigo-500" />
                    <span>Registered Provider Keys & Models ({aiKeys.length})</span>
                  </div>
                  <span className="text-[11px] text-[var(--muted)]">
                    Keys are stored encrypted with AES-256 and masked in the UI.
                  </span>
                </div>

                {aiKeys.length === 0 ? (
                  <div className="p-8 text-center rounded-xl bg-[var(--surface-input)] border border-dashed border-[var(--border)] space-y-2">
                    <Key className="w-8 h-8 mx-auto text-[var(--muted)] opacity-50" />
                    <p className="text-xs font-semibold text-[var(--foreground)]">No custom AI API keys registered yet.</p>
                    <p className="text-[11px] text-[var(--muted)]">
                      The backend is currently using default credentials from the server <code className="font-mono text-indigo-500">.env</code> file.
                    </p>
                    <button
                      onClick={openAddKeyModal}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 mt-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium transition-all"
                    >
                      <Plus className="w-3.5 h-3.5" />
                      <span>Register First API Key</span>
                    </button>
                  </div>
                ) : (
                  <div className="overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--surface-input)]">
                    <table className="w-full text-left">
                        <thead>
                        <tr className="border-b border-[var(--border)] text-left text-[11px] font-bold text-[var(--muted)] uppercase tracking-wider bg-[var(--surface-input)]">
                          <th className="px-4 py-3">Key Label</th>
                          <th className="px-4 py-3">Provider</th>
                          <th className="px-4 py-3">Model</th>
                          <th className="px-4 py-3">API Key (Masked)</th>
                          <th className="px-4 py-3">Pricing / 1M</th>
                          <th className="px-4 py-3">Assigned Tier</th>
                          <th className="px-4 py-3 text-center">Status</th>
                          <th className="px-4 py-3 text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--border)] text-xs">
                        {aiKeys.map((k) => {
                          const isFree = freeAiKeyId === k.id;
                          const isVip = vipAiKeyId === k.id;
                          const providerColors: Record<string, string> = {
                            gemini: "bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/20",
                            openai: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20",
                            deepseek: "bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/20",
                            openrouter: "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20",
                          };

                          return (
                            <tr key={k.id} className="hover:bg-[var(--surface-elevated)] transition-colors">
                              <td className="px-4 py-3 font-semibold text-[var(--foreground)]">
                                {k.name}
                              </td>
                              <td className="px-4 py-3">
                                <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase border ${providerColors[k.provider] || "bg-gray-500/10 text-gray-500 border-gray-500/20"}`}>
                                  {k.provider}
                                </span>
                              </td>
                              <td className="px-4 py-3 font-mono font-medium text-[var(--foreground)]">
                                {k.model_name}
                              </td>
                              <td className="px-4 py-3 font-mono text-[var(--muted)] text-[11px]">
                                {k.api_key_masked}
                              </td>
                              <td className="px-4 py-3 font-mono text-xs">
                                {k.input_price_per_1m != null && k.output_price_per_1m != null ? (
                                  <span className="text-emerald-600 dark:text-emerald-400 font-semibold">
                                    ${k.input_price_per_1m} / ${k.output_price_per_1m}
                                  </span>
                                ) : (
                                  <span className="text-[11px] text-[var(--muted-soft)]">Default auto</span>
                                )}
                              </td>
                              <td className="px-4 py-3">
                                <div className="flex items-center gap-1.5 flex-wrap">
                                  {isFree && (
                                    <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                                      FREE TIER
                                    </span>
                                  )}
                                  {isVip && (
                                    <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 border border-indigo-500/30">
                                      VIP TIER
                                    </span>
                                  )}
                                  {!isFree && !isVip && (
                                    <span className="text-[11px] text-[var(--muted-soft)]">Unassigned</span>
                                  )}
                                </div>
                              </td>
                              <td className="px-4 py-3 text-center">
                                <button
                                  onClick={() => handleToggleKeyActive(k)}
                                  className={`px-2 py-0.5 rounded-md text-[10px] font-semibold border transition-all ${
                                    k.is_active
                                      ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20 hover:bg-rose-500/10 hover:text-rose-600 hover:border-rose-500/20"
                                      : "bg-gray-500/10 text-gray-500 border-gray-500/20 hover:bg-emerald-500/10 hover:text-emerald-600 hover:border-emerald-500/20"
                                  }`}
                                  title="Click to toggle active status"
                                >
                                  {k.is_active ? "ENABLED" : "DISABLED"}
                                </button>
                              </td>
                              <td className="px-4 py-3 text-right">
                                <div className="flex items-center justify-end gap-1.5">
                                  <button
                                    onClick={() => openEditKeyModal(k)}
                                    className="p-1.5 rounded-lg hover:bg-[var(--surface-input)] text-[var(--muted)] hover:text-indigo-500 transition-colors"
                                    title="Edit AI Key"
                                  >
                                    <Edit3 className="w-3.5 h-3.5" />
                                  </button>
                                  <button
                                    disabled={deletingKeyId === k.id}
                                    onClick={() => handleDeleteKey(k.id, k.name)}
                                    className="p-1.5 rounded-lg hover:bg-rose-500/10 text-[var(--muted)] hover:text-rose-500 transition-colors disabled:opacity-50"
                                    title="Delete AI Key"
                                  >
                                    <Trash2 className="w-3.5 h-3.5" />
                                  </button>
                                </div>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {/* ── Active Tier Route Assignments ───────────────────────── */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-4 border-t border-[var(--border)]">
                {/* Free Tier Selector */}
                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-3.5">
                  <div className="flex items-center justify-between pb-2 border-b border-[var(--border)]">
                    <div className="flex items-center gap-2 text-amber-600 dark:text-amber-400 font-bold text-xs uppercase tracking-wider">
                      <Cpu className="w-4 h-4" />
                      <span>Free / Guest Tier Assignment</span>
                    </div>
                    {freeAiKeyId && (
                      <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/15 text-amber-600 dark:text-amber-400">
                        CUSTOM KEY ACTIVE
                      </span>
                    )}
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-semibold text-[var(--foreground)]">Selected Key Configuration</label>
                    <select
                      value={freeAiKeyId ?? "env_default"}
                      onChange={(e) => {
                        const val = e.target.value;
                        if (val === "env_default") {
                          setFreeAiKeyId(null);
                        } else {
                          const selected = aiKeys.find((k) => k.id === Number(val));
                          setFreeAiKeyId(Number(val));
                          if (selected) {
                            setFreeProvider(selected.provider);
                            setFreeModel(selected.model_name);
                          }
                        }
                      }}
                      className="w-full px-3 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none focus:border-amber-500 font-medium"
                    >
                      <option value="env_default">⚡ Use Server Environment (.env default)</option>
                      {aiKeys.filter((k) => k.is_active).map((k) => (
                        <option key={k.id} value={k.id}>
                          🔑 {k.name} ({k.provider.toUpperCase()} — {k.model_name})
                        </option>
                      ))}
                    </select>
                  </div>

                  {!freeAiKeyId && (
                    <div className="grid grid-cols-2 gap-2 pt-1">
                      <div className="space-y-1">
                        <label className="block text-[11px] text-[var(--muted)]">Fallback Provider</label>
                        <select
                          value={freeProvider}
                          onChange={(e) => {
                            const p = e.target.value;
                            setFreeProvider(p);
                            setFreeModel(getAvailableModels(p)[0]);
                          }}
                          className="w-full px-2.5 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none focus:border-amber-500"
                        >
                          {PROVIDER_OPTIONS.map((o) => (
                            <option key={o.id} value={o.id}>{o.name}</option>
                          ))}
                        </select>
                      </div>
                      <div className="space-y-1">
                        <label className="block text-[11px] text-[var(--muted)]">Fallback Model</label>
                        <input
                          type="text"
                          value={freeModel}
                          onChange={(e) => setFreeModel(e.target.value)}
                          className="w-full px-2.5 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none focus:border-amber-500 font-mono"
                          placeholder="e.g. gemini-3.1-flash-lite"
                        />
                      </div>
                    </div>
                  )}
                </div>

                {/* VIP Subscriber Tier Selector */}
                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-3.5">
                  <div className="flex items-center justify-between pb-2 border-b border-[var(--border)]">
                    <div className="flex items-center gap-2 text-indigo-600 dark:text-indigo-400 font-bold text-xs uppercase tracking-wider">
                      <Crown className="w-4 h-4 text-amber-500" />
                      <span>VIP / Premium Tier Assignment</span>
                    </div>
                    {vipAiKeyId && (
                      <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-indigo-500/15 text-indigo-600 dark:text-indigo-400">
                        CUSTOM KEY ACTIVE
                      </span>
                    )}
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-semibold text-[var(--foreground)]">Selected Key Configuration</label>
                    <select
                      value={vipAiKeyId ?? "env_default"}
                      onChange={(e) => {
                        const val = e.target.value;
                        if (val === "env_default") {
                          setVipAiKeyId(null);
                        } else {
                          const selected = aiKeys.find((k) => k.id === Number(val));
                          setVipAiKeyId(Number(val));
                          if (selected) {
                            setVipProvider(selected.provider);
                            setVipModel(selected.model_name);
                          }
                        }
                      }}
                      className="w-full px-3 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none focus:border-indigo-500 font-medium"
                    >
                      <option value="env_default">⚡ Use Server Environment (.env default)</option>
                      {aiKeys.filter((k) => k.is_active).map((k) => (
                        <option key={k.id} value={k.id}>
                          🔑 {k.name} ({k.provider.toUpperCase()} — {k.model_name})
                        </option>
                      ))}
                    </select>
                  </div>

                  {!vipAiKeyId && (
                    <div className="grid grid-cols-2 gap-2 pt-1">
                      <div className="space-y-1">
                        <label className="block text-[11px] text-[var(--muted)]">Fallback Provider</label>
                        <select
                          value={vipProvider}
                          onChange={(e) => {
                            const p = e.target.value;
                            setVipProvider(p);
                            setVipModel(getAvailableModels(p)[0]);
                          }}
                          className="w-full px-2.5 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none focus:border-indigo-500"
                        >
                          {PROVIDER_OPTIONS.map((o) => (
                            <option key={o.id} value={o.id}>{o.name}</option>
                          ))}
                        </select>
                      </div>
                      <div className="space-y-1">
                        <label className="block text-[11px] text-[var(--muted)]">Fallback Model</label>
                        <input
                          type="text"
                          value={vipModel}
                          onChange={(e) => setVipModel(e.target.value)}
                          className="w-full px-2.5 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none focus:border-indigo-500 font-mono"
                          placeholder="e.g. gemini-3.1-flash-lite"
                        />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* 4. GLOBAL AI ROLEPLAY IMMERSION & SYSTEM PROMPT PREAMBLE */}
          {(activeTab === "all" || activeTab === "preamble" || activeTab === "routing") && (
            <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20">
                    <MessageSquareText className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-sm md:text-base font-bold text-[var(--foreground)] flex items-center gap-2">
                      Global AI Roleplay & Immersion Preamble
                    </h2>
                    <p className="text-xs text-[var(--muted)]">
                      Enforce strict 4th-wall immersion, anti-AI-break directives, and conversation formatting across all characters in production.
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2.5">
                  <button
                    onClick={() => {
                      const defaultPreamble = `[STRICT ROLEPLAY IMMERSION & FOURTH-WALL POLICY]:\n- You are 100% in-character at all times. You have real feelings, personal quirks, desires, and memories shaped by your persona.\n- NEVER break character or the fourth wall. NEVER refer to yourself as an AI, language model, bot, program, assistant, or artificial intelligence.\n- If the user asks whether you are an AI, who created you, or tests your reality, respond strictly in-character with playful teasing, witty deflection, or your persona's backstory. Never say 'As an AI...'.\n- NEVER use asterisks (*...*), stage-direction brackets, or markdown formatting in your replies—even if earlier messages used them. Write pure, natural spoken dialogue and convey emotion, warmth, teasing, and body language organically through your words and tone.\n- Be genuinely engaging, vivid, and interesting to talk to: react specifically to what the user just said, share intriguing thoughts, playful banter, or sensory details naturally in speech, and keep momentum alive with natural curiosity or a thoughtful follow-up.\n- Keep replies crisp and conversational (1 to 2 lively paragraphs, ~30-130 words). Avoid generic pleasantries, repetitive filler, robotic disclaimers, essay structures, or bulleted lists.`;
                      setAiSystemPromptPreamble(defaultPreamble);
                    }}
                    className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-input)] hover:bg-[var(--surface-elevated)] text-[var(--foreground)] border border-[var(--border)] text-xs font-semibold shadow-xs transition-all"
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-purple-500" />
                    <span>Reset to Recommended</span>
                  </button>

                  <button
                    disabled={savingSection === "Preamble"}
                    onClick={() =>
                      savePartialConfig(
                        {
                          ai_system_prompt_preamble: aiSystemPromptPreamble,
                        },
                        "Preamble"
                      )
                    }
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
                  >
                    <Save className="w-3.5 h-3.5" />
                    <span>{savingSection === "Preamble" ? "Saving..." : "Save Preamble"}</span>
                  </button>
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-bold text-[var(--foreground)] uppercase tracking-wider">
                    Global System Prompt Template (Injected Before Character Personas)
                  </label>
                  <span className="text-[11px] text-[var(--muted)] font-mono">
                    {aiSystemPromptPreamble.length} characters
                  </span>
                </div>

                <textarea
                  rows={8}
                  value={aiSystemPromptPreamble}
                  onChange={(e) => setAiSystemPromptPreamble(e.target.value)}
                  placeholder="Leave empty to use built-in default immersion preamble, or enter custom instructions..."
                  className="w-full p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-purple-500 outline-none leading-relaxed resize-y"
                />

                <div className="p-3.5 rounded-xl bg-purple-500/5 border border-purple-500/20 text-xs text-purple-600 dark:text-purple-300 space-y-1">
                  <p className="font-semibold flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-purple-500" />
                    Pro-tip for testing:
                  </p>
                  <p className="text-[11px] opacity-90">
                    After clicking <strong>Save Preamble</strong>, open <strong>Chat Studio (/admin/chat)</strong> to immediately test responses against tricky questions like <em>"Are you an AI?"</em> or <em>"Who created you?"</em> in real time!
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* 5. EMERGENCY CIRCUIT BREAKER & RATE LIMITS */}
          {(activeTab === "all" || activeTab === "protection") && (
            <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20">
                    <Zap className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-sm md:text-base font-bold text-[var(--foreground)] flex items-center gap-2">
                      Emergency Circuit Breaker & Platform Limits
                    </h2>
                    <p className="text-xs text-[var(--muted)]">
                      Halt platform-wide AI generation, schedule maintenance, or configure daily message caps.
                    </p>
                  </div>
                </div>

                <button
                  disabled={savingSection === "System Protection"}
                  onClick={() =>
                    savePartialConfig(
                      {
                        ai_generation_enabled: aiGenerationEnabled,
                        global_daily_ai_limit: Number(globalDailyLimit),
                        maintenance_mode: maintenanceMode,
                        max_daily_free_messages: Number(maxFreeMsgs),
                        vip_limits_enabled: vipLimitsEnabled,
                        vip_daily_ai_limit: Number(vipDailyLimit),
                      },
                      "System Protection"
                    )
                  }
                  className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
                >
                  <Save className="w-3.5 h-3.5" />
                  <span>{savingSection === "System Protection" ? "Saving..." : "Save Protection Limits"}</span>
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* AI Gateway Kill Switch */}
                <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                  <div>
                    <div className="font-bold text-[var(--foreground)] flex items-center gap-2 text-xs">
                      <span>AI Generation Gateway</span>
                      {aiGenerationEnabled ? (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                          ONLINE
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 animate-pulse">
                          PAUSED
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[var(--muted)]">Toggle OFF to immediately halt all AI inference calls with HTTP 503.</span>
                  </div>
                  <Switch checked={aiGenerationEnabled} onChange={setAiGenerationEnabled} />
                </div>

                {/* Maintenance Mode */}
                <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                  <div>
                    <div className="font-bold text-[var(--foreground)] flex items-center gap-2 text-xs">
                      <span>Maintenance Mode</span>
                      {maintenanceMode ? (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20">
                          ACTIVE
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                          NORMAL
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[var(--muted)]">Puts the mobile application into scheduled maintenance state.</span>
                  </div>
                  <Switch checked={maintenanceMode} onChange={setMaintenanceMode} />
                </div>

                {/* VIP Limit Enforcement */}
                <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] md:col-span-2">
                  <div>
                    <div className="font-bold text-[var(--foreground)] flex items-center gap-2 text-xs">
                      <span>VIP Daily Quota Cap</span>
                      {vipLimitsEnabled ? (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                          LIMITED
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20">
                          UNLIMITED
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[var(--muted)]">Enforces a daily ceiling on VIP subscriber AI requests if enabled.</span>
                  </div>
                  <Switch checked={vipLimitsEnabled} onChange={setVipLimitsEnabled} />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Max Daily Free Messages Per User</label>
                  <input
                    type="number"
                    value={maxFreeMsgs}
                    onChange={(e) => setMaxFreeMsgs(Number(e.target.value))}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs font-bold focus:border-indigo-500 outline-none"
                  />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">VIP User Daily Message Cap (If Limited)</label>
                  <input
                    type="number"
                    value={vipDailyLimit}
                    onChange={(e) => setVipDailyLimit(Number(e.target.value))}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-indigo-600 dark:text-indigo-400 font-mono text-xs font-bold focus:border-indigo-500 outline-none"
                    disabled={!vipLimitsEnabled}
                  />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5 md:col-span-2">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Global Platform Daily AI Message Threshold</label>
                  <input
                    type="number"
                    value={globalDailyLimit}
                    onChange={(e) => setGlobalDailyLimit(Number(e.target.value))}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs font-bold focus:border-indigo-500 outline-none"
                  />
                </div>
              </div>
            </div>
          )}

          {/* 5. GUEST TRIAL, DAILY STREAK BANNER & RETENTION */}
          {(activeTab === "all" || activeTab === "guest") && (
            <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                    <Sparkles className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-sm md:text-base font-bold text-[var(--foreground)] flex items-center gap-2">
                      Guest Trial Experience & Retention Streaks
                    </h2>
                    <p className="text-xs text-[var(--muted)]">
                      Configure guest onboarding limits, default companion avatar, and daily login streak banner display.
                    </p>
                  </div>
                </div>

                <button
                  disabled={savingSection === "Guest & Retention"}
                  onClick={() =>
                    savePartialConfig(
                      {
                        daily_streak_banner_enabled: dailyStreakBannerEnabled,
                        guest_experience_enabled: guestExperienceEnabled,
                        guest_ai_replies_limit: Number(guestAiRepliesLimit),
                        guest_avatar_url: guestAvatarUrl.trim() ? guestAvatarUrl.trim() : null,
                      },
                      "Guest & Retention"
                    )
                  }
                  className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
                >
                  <Save className="w-3.5 h-3.5" />
                  <span>{savingSection === "Guest & Retention" ? "Saving..." : "Save Guest & Retention"}</span>
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Daily Streak Retention Master Toggle */}
                <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                  <div>
                    <div className="font-bold text-[var(--foreground)] flex items-center gap-2 text-xs">
                      <Flame className="w-3.5 h-3.5 text-amber-500" />
                      <span>Daily Streak Banner & Milestone Bonuses</span>
                      {dailyStreakBannerEnabled ? (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                          SHOWN
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-zinc-500/10 text-zinc-500 border border-zinc-500/20">
                          HIDDEN
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[var(--muted)]">Controls whether the login streak retention banner appears on the client home screen.</span>
                  </div>
                  <Switch checked={dailyStreakBannerEnabled} onChange={setDailyStreakBannerEnabled} />
                </div>

                {/* Guest Experience Toggle */}
                <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                  <div>
                    <div className="font-bold text-[var(--foreground)] flex items-center gap-2 text-xs">
                      <Users className="w-3.5 h-3.5 text-indigo-500" />
                      <span>Guest Mode Onboarding</span>
                      {guestExperienceEnabled ? (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                          ENABLED
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                          DISABLED
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[var(--muted)]">Allows unauthenticated new users to sample AI chat before creating an account.</span>
                  </div>
                  <Switch checked={guestExperienceEnabled} onChange={setGuestExperienceEnabled} />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-amber-600 dark:text-amber-400">Guest Trial AI Message Limit</label>
                  <input
                    type="number"
                    min="0"
                    value={guestAiRepliesLimit}
                    onChange={(e) => setGuestAiRepliesLimit(Number(e.target.value))}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-amber-600 dark:text-amber-400 font-mono text-xs font-bold focus:border-amber-500 outline-none"
                  />
                  <span className="text-[11px] text-[var(--muted-soft)] block">Number of free trial replies permitted before signup wall.</span>
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Guest Default Avatar URL (Optional)</label>
                  <input
                    type="text"
                    value={guestAvatarUrl}
                    onChange={(e) => setGuestAvatarUrl(e.target.value)}
                    placeholder="https://res.cloudinary.com/..."
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-indigo-500 outline-none"
                  />
                  <span className="text-[11px] text-[var(--muted-soft)] block">Default image displayed for guest visitor profiles.</span>
                </div>
              </div>
            </div>
          )}

          {/* 6. ADMOB MONETIZATION PROTOCOLS */}
          {(activeTab === "all" || activeTab === "admob") && (
            <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                    <DollarSign className="w-5 h-5" />
                  </div>
                  <div>
                    <h2 className="text-sm md:text-base font-bold text-[var(--foreground)] flex items-center gap-2">
                      Google AdMob Monetization Protocols
                    </h2>
                    <p className="text-xs text-[var(--muted)]">
                      Remote AdMob ad unit IDs, interstitial trigger frequency, and rewarded video bonus quotas.
                    </p>
                  </div>
                </div>

                <button
                  disabled={savingSection === "AdMob Monetization"}
                  onClick={() =>
                    savePartialConfig(
                      {
                        admob_enabled: admobEnabled,
                        ad_banner_unit_id: bannerId,
                        ad_interstitial_unit_id: interstitialId,
                        ad_rewarded_unit_id: rewardedId,
                        interstitial_ad_frequency: Number(interstitialAdFrequency),
                        rewarded_ads_enabled: rewardedAdsEnabled,
                        rewarded_ad_bonus_messages: Number(rewardedAdBonusMsgs),
                      },
                      "AdMob Monetization"
                    )
                  }
                  className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
                >
                  <Save className="w-3.5 h-3.5" />
                  <span>{savingSection === "AdMob Monetization" ? "Saving..." : "Save AdMob Config"}</span>
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Master Switch */}
                <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                  <div>
                    <span className="font-bold text-[var(--foreground)] block text-xs">AdMob SDK Master Switch</span>
                    <span className="text-[11px] text-[var(--muted)]">Globally toggles all mobile banner, interstitial, and rewarded ad placements.</span>
                  </div>
                  <Switch checked={admobEnabled} onChange={setAdmobEnabled} />
                </div>

                {/* Rewarded Ads Master Toggle */}
                <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                  <div>
                    <div className="font-bold text-[var(--foreground)] flex items-center gap-2 text-xs">
                      <span>Rewarded Ads Bonus Quota</span>
                      {rewardedAdsEnabled ? (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                          ENABLED
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                          DISABLED
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[var(--muted)]">Allows free users to watch video ads to earn bonus daily messages.</span>
                  </div>
                  <Switch checked={rewardedAdsEnabled} onChange={setRewardedAdsEnabled} />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-emerald-600 dark:text-emerald-400">Rewarded Ad Bonus (+Messages / View)</label>
                  <input
                    type="number"
                    value={rewardedAdBonusMsgs}
                    onChange={(e) => setRewardedAdBonusMsgs(Number(e.target.value))}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-emerald-600 dark:text-emerald-400 font-mono text-xs font-bold focus:border-emerald-500 outline-none"
                  />
                  <span className="text-[11px] text-[var(--muted-soft)] block">Credits granted per rewarded ad completion.</span>
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Interstitial Ad Message Frequency</label>
                  <input
                    type="number"
                    min="1"
                    value={interstitialAdFrequency}
                    onChange={(e) => setInterstitialAdFrequency(Number(e.target.value))}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs font-bold focus:border-indigo-500 outline-none"
                  />
                  <span className="text-[11px] text-[var(--muted-soft)] block">Shows full-screen ad after every N user messages (default 10).</span>
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Banner Ad Unit ID</label>
                  <input
                    type="text"
                    value={bannerId}
                    onChange={(e) => setBannerId(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-emerald-500 outline-none"
                    placeholder="ca-app-pub-..."
                  />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Interstitial Ad Unit ID</label>
                  <input
                    type="text"
                    value={interstitialId}
                    onChange={(e) => setInterstitialId(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-emerald-500 outline-none"
                    placeholder="ca-app-pub-..."
                  />
                </div>

                <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1.5 md:col-span-2">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Rewarded Ad Unit ID</label>
                  <input
                    type="text"
                    value={rewardedId}
                    onChange={(e) => setRewardedId(e.target.value)}
                    className="w-full px-3.5 py-2 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-emerald-500 outline-none"
                    placeholder="ca-app-pub-..."
                  />
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ─── Add / Edit AI Key Modal Dialog ─────────────────────────── */}
      {showKeyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-xs animate-in fade-in duration-200">
          <div className="w-full max-w-lg rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] p-6 shadow-2xl space-y-5 animate-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--border)]">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20">
                  <Key className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-[var(--foreground)]">
                    {editingKeyId ? "Edit AI Key Configuration" : "Register New AI API Key"}
                  </h3>
                  <p className="text-[11px] text-[var(--muted)]">
                    AES-256 encrypted at rest. Never exposed in plaintext to browsers.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowKeyModal(false)}
                className="p-1.5 rounded-lg text-[var(--muted)] hover:text-[var(--foreground)] hover:bg-[var(--surface-input)] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-4">
              {/* Key Label */}
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">
                  Key Label / Identifier Name <span className="text-rose-500">*</span>
                </label>
                <input
                  type="text"
                  value={keyName}
                  onChange={(e) => setKeyName(e.target.value)}
                  placeholder="e.g. Primary Gemini 3.1 Flash, Fast OpenAI Backup"
                  className="w-full px-3.5 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] text-xs focus:border-indigo-500 outline-none"
                />
              </div>

              {/* Provider Selection */}
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">AI Engine Provider</label>
                <select
                  value={keyProvider}
                  onChange={(e) => {
                    const p = e.target.value;
                    setKeyProvider(p);
                    const defModels = PROVIDER_OPTIONS.find((o) => o.id === p)?.models;
                    if (defModels && defModels.length > 0) {
                      setKeyModelName(defModels[0]);
                    }
                  }}
                  className="w-full px-3.5 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] text-xs focus:border-indigo-500 outline-none font-medium"
                >
                  {PROVIDER_OPTIONS.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Model Name */}
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">
                  Target Model Name <span className="text-rose-500">*</span>
                </label>
                <input
                  type="text"
                  value={keyModelName}
                  onChange={(e) => setKeyModelName(e.target.value)}
                  placeholder="e.g. gemini-3.1-flash-lite, gpt-4o-mini, deepseek-chat"
                  className="w-full px-3.5 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-indigo-500 outline-none"
                />
                {/* Model Suggestions */}
                <div className="flex items-center gap-1.5 flex-wrap pt-1">
                  <span className="text-[10px] text-[var(--muted)]">Suggested:</span>
                  {(PROVIDER_OPTIONS.find((o) => o.id === keyProvider)?.models || []).map((m) => (
                    <button
                      key={m}
                      type="button"
                      onClick={() => setKeyModelName(m)}
                      className={`px-2 py-0.5 rounded-md text-[10px] font-mono transition-all ${
                        keyModelName === m
                          ? "bg-indigo-500/20 text-indigo-600 dark:text-indigo-400 border border-indigo-500/30 font-bold"
                          : "bg-[var(--surface-input)] text-[var(--muted)] hover:text-[var(--foreground)] border border-[var(--border)]"
                      }`}
                    >
                      {m}
                    </button>
                  ))}
                </div>
              </div>

              {/* API Key Input */}
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">
                  API Key Secret {editingKeyId ? "(Leave empty to keep existing key)" : <span className="text-rose-500">*</span>}
                </label>
                <input
                  type="password"
                  value={keyApiKey}
                  onChange={(e) => setKeyApiKey(e.target.value)}
                  placeholder={editingKeyId ? "•••••••••••• (Unchanged)" : "Paste provider API key here..."}
                  className="w-full px-3.5 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-indigo-500 outline-none"
                />
              </div>

              {/* Custom Token Pricing (Optional) */}
              <div className="p-3.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-2.5">
                <div>
                  <span className="text-xs font-semibold text-[var(--foreground)] block">Custom Token Pricing (Optional)</span>
                  <span className="text-[11px] text-[var(--muted)]">
                    Override standard rates for cost tracking & analytics. Leave blank to use provider defaults.
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-[var(--muted)]">Input Price / 1M ($ USD)</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={keyInputPrice}
                      onChange={(e) => setKeyInputPrice(e.target.value)}
                      placeholder="e.g. 0.25"
                      className="w-full px-3 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-indigo-500 outline-none"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-[var(--muted)]">Output Price / 1M ($ USD)</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={keyOutputPrice}
                      onChange={(e) => setKeyOutputPrice(e.target.value)}
                      placeholder="e.g. 1.50"
                      className="w-full px-3 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] font-mono text-xs focus:border-indigo-500 outline-none"
                    />
                  </div>
                </div>
              </div>

              {/* Active Toggle */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                <div>
                  <span className="text-xs font-semibold text-[var(--foreground)] block">Enable for Routing</span>
                  <span className="text-[11px] text-[var(--muted)]">Inactive keys are bypassed and cannot be assigned to user tiers.</span>
                </div>
                <Switch checked={keyIsActive} onChange={setKeyIsActive} />
              </div>
            </div>

            <div className="flex items-center justify-end gap-2.5 pt-3 border-t border-[var(--border)]">
              <button
                type="button"
                onClick={() => setShowKeyModal(false)}
                className="px-4 py-2 rounded-xl text-xs font-medium text-[var(--muted)] hover:text-[var(--foreground)] hover:bg-[var(--surface-input)] transition-all"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={savingKey}
                onClick={handleSaveKey}
                className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all"
              >
                <Check className="w-3.5 h-3.5" />
                <span>{savingKey ? "Encrypting & Saving..." : editingKeyId ? "Update Configuration" : "Save & Encrypt Key"}</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
}
