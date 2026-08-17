"use client";

import { useEffect, useState } from "react";
import { api, AppConfig } from "@/lib/api";
import Switch from "@/components/ui/Switch";
import Toast from "@/components/ui/Toast";
import {
  ShieldCheck,
  Key,
  Cpu,
  Crown,
  DollarSign,
  Save,
  ShieldAlert,
  Cloud,
  Mail,
  Chrome,
  Zap,
  Smartphone,
  AlertCircle,
  Terminal,
  Activity,
  CheckCircle2,
  Lock,
  Radio,
  Sliders,
} from "lucide-react";

const PROVIDER_OPTIONS = [
  { id: "gemini", name: "Google Gemini AI", models: ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-flash-latest"] },
  { id: "openai", name: "OpenAI GPT-4", models: ["gpt-4o-mini", "gpt-4o"] },
  { id: "deepseek", name: "DeepSeek Engine", models: ["deepseek-chat", "deepseek-reasoner"] },
  { id: "openrouter", name: "OpenRouter / Custom AI", models: ["moonshot-v1-8k", "meta-llama/llama-3.3-70b-instruct"] },
];


export default function ConfigPage() {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [savingSection, setSavingSection] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);

  // Form State
  const [admobEnabled, setAdmobEnabled] = useState(true);
  const [bannerId, setBannerId] = useState("");
  const [interstitialId, setInterstitialId] = useState("");
  const [rewardedId, setRewardedId] = useState("");
  const [maxFreeMsgs, setMaxFreeMsgs] = useState(50);
  const [maintenanceMode, setMaintenanceMode] = useState(false);

  // AI Emergency Kill Switch Controls
  const [aiGenerationEnabled, setAiGenerationEnabled] = useState(true);
  const [globalDailyLimit, setGlobalDailyLimit] = useState(10000);

  // App Release Version Control (Soft & Hard Updates)
  const [minSupportedVersion, setMinSupportedVersion] = useState("1.0.0");
  const [latestVersion, setLatestVersion] = useState("1.0.0");
  const [forceUpdateMessage, setForceUpdateMessage] = useState("A critical update is required to continue using the application.");
  const [playStoreUrl, setPlayStoreUrl] = useState("https://play.google.com/store/apps/details?id=com.luma.ai");

  // Provider Vault & Model Routing
  const [geminiKey, setGeminiKey] = useState("");
  const [openaiKey, setOpenaiKey] = useState("");
  const [deepseekKey, setDeepseekKey] = useState("");
  const [openrouterKey, setOpenrouterKey] = useState("");

  // Cloud CDN Settings
  const [cloudName, setCloudName] = useState("");
  const [cdnApiKey, setCdnApiKey] = useState("");
  const [cdnApiSecret, setCdnApiSecret] = useState("");

  // Google OAuth Settings
  const [googleClientId, setGoogleClientId] = useState("");

  // Email SMTP Settings
  const [smtpHost, setSmtpHost] = useState("");
  const [smtpPort, setSmtpPort] = useState(587);
  const [smtpUser, setSmtpUser] = useState("");
  const [smtpPassword, setSmtpPassword] = useState("");
  const [smtpFromEmail, setSmtpFromEmail] = useState("");

  const [freeProvider, setFreeProvider] = useState("gemini");
  const [freeModel, setFreeModel] = useState("gemini-2.5-flash");

  const [vipProvider, setVipProvider] = useState("gemini");
  const [vipModel, setVipModel] = useState("gemini-2.5-flash");


  const fetchConfig = async () => {
    setLoading(true);
    try {
      const res = await api.get("/admin/config");
      const data: AppConfig = res.data;
      setConfig(data);
      setAdmobEnabled(data.admob_enabled);
      setBannerId(data.ad_banner_unit_id);
      setInterstitialId(data.ad_interstitial_unit_id);
      setRewardedId(data.ad_rewarded_unit_id);
      setMaxFreeMsgs(data.max_daily_free_messages);
      setMaintenanceMode(data.maintenance_mode);

      setAiGenerationEnabled(data.ai_generation_enabled ?? true);
      setGlobalDailyLimit(data.global_daily_ai_limit ?? 10000);

      setMinSupportedVersion(data.min_supported_version || "1.0.0");
      setLatestVersion(data.latest_version || "1.0.0");
      setForceUpdateMessage(data.force_update_message || "A critical update is required to continue using the application.");
      setPlayStoreUrl(data.play_store_url || "https://play.google.com/store/apps/details?id=com.luma.ai");

      setGeminiKey(data.gemini_api_key || "");
      setOpenaiKey(data.openai_api_key || "");
      setDeepseekKey(data.deepseek_api_key || "");
      setOpenrouterKey(data.openrouter_api_key || "");

      setCloudName(data.cloudinary_cloud_name || "");
      setCdnApiKey(data.cloudinary_api_key || "");
      setCdnApiSecret(data.cloudinary_api_secret || "");

      setGoogleClientId(data.google_client_id || "");

      setSmtpHost(data.smtp_host || "");
      setSmtpPort(data.smtp_port || 587);
      setSmtpUser(data.smtp_user || "");
      setSmtpPassword(data.smtp_password || "");
      setSmtpFromEmail(data.smtp_from_email || "");

      setFreeProvider(data.free_user_provider || "gemini");
      setFreeModel(data.free_user_model || "gemini-3.5-flash");
      setVipProvider(data.vip_user_provider || "gemini");
      setVipModel(data.vip_user_model || "gemini-3.5-flash");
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
      setConfig(res.data);
      setToast({ msg: `System Vault: ${sectionName} parameters committed successfully.`, type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || `Failed to update ${sectionName}.`, type: "error" });
    } finally {
      setSavingSection(null);
    }
  };

  const getAvailableModels = (prov: string) => {
    const p = PROVIDER_OPTIONS.find((o) => o.id === prov);
    return p ? p.models : ["gemini-3.5-flash"];
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-zinc-400 gap-3 font-mono text-sm">
        <Activity className="w-5 h-5 animate-spin text-cyan-500" />
        Establishing secure vault connection...
      </div>
    );
  }

  const isHardUpdateActive = minSupportedVersion !== "1.0.0" && minSupportedVersion === latestVersion;

  return (
    <div className="space-y-8 w-full">
      {/* Title Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-6">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider mb-1">
            <Terminal className="w-4 h-4 text-cyan-500" />
            <span>Cybersecurity Vault & Command Gateway</span>
          </div>
          <h1 className="text-3xl font-black tracking-tight text-white flex items-center gap-3">
            <ShieldCheck className="w-8 h-8 text-cyan-400" />
            Remote System Vault & Security Controls
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Configure Google Play version constraints, multi-provider credentials, emergency kill switches, and monetization protocols.
          </p>
        </div>
      </div>

      <div className="space-y-6 w-full">
        {/* 1. PLAY STORE APP VERSIONING & UPDATE MANAGEMENT */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-64 h-64 bg-cyan-500/5 blur-3xl rounded-full pointer-events-none" />
          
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
              <button
                type="button"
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
                disabled={savingSection === "Version Control"}
                className="flex items-center gap-2 px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-cyan-600/20 border border-cyan-400/30"
              >
                <Save className="w-3.5 h-3.5" />
                {savingSection === "Version Control" ? "Committing..." : "Commit Version Control"}
              </button>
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
              <span className="text-[11px] text-zinc-500 block">
                Triggers non-blocking <strong>Soft Update (Optional)</strong> for older builds.
              </span>
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Minimum Supported Version</label>
              <input
                type="text"
                value={minSupportedVersion}
                onChange={(e) => setMinSupportedVersion(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-700 text-rose-400 font-mono text-sm focus:border-rose-500 outline-none font-bold"
                placeholder="1.0.0"
              />
              <span className="text-[11px] text-zinc-500 block">
                Set equal to <code>Latest Version</code> to trigger <strong>Mandatory Hard Update</strong> screen.
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Force Update User Notice</label>
              <input
                type="text"
                value={forceUpdateMessage}
                onChange={(e) => setForceUpdateMessage(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs focus:border-cyan-500 outline-none"
                placeholder="A critical security & feature update is required to continue using Luma."
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Google Play Store APK URL</label>
              <input
                type="text"
                value={playStoreUrl}
                onChange={(e) => setPlayStoreUrl(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-cyan-500 outline-none"
                placeholder="https://play.google.com/store/apps/details?id=com.luma.ai"
              />
            </div>
          </div>
        </div>

        {/* 2. AI EMERGENCY KILL SWITCH & COST GUARDS */}
        <div className="p-6 rounded-2xl border border-rose-500/30 bg-[#0E0E12]/90 space-y-6 shadow-xl relative overflow-hidden">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-rose-500/20 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20">
                <Zap className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Emergency Circuit Breaker & Cost Protection
                </h2>
                <p className="text-xs text-zinc-400">
                  Instantly halt platform-wide AI generation requests if anomaly cost spikes occur.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                savePartialConfig(
                  {
                    ai_generation_enabled: aiGenerationEnabled,
                    global_daily_ai_limit: Number(globalDailyLimit),
                  },
                  "Emergency Controls"
                )
              }
              disabled={savingSection === "Emergency Controls"}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-rose-600/20 border border-rose-400/30 self-end md:self-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {savingSection === "Emergency Controls" ? "Committing..." : "Commit Circuit Breaker"}
            </button>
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

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono">Global Daily AI Message Threshold</label>
              <input
                type="number"
                value={globalDailyLimit}
                onChange={(e) => setGlobalDailyLimit(Number(e.target.value))}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white font-mono text-sm font-bold focus:border-rose-500 outline-none"
              />
              <span className="text-[11px] text-zinc-500 block">Maximum cumulative AI messages allowed per 24h window across all users.</span>
            </div>
          </div>
        </div>

        {/* 3. AI PROVIDER API KEY VAULT */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-violet-500/10 text-violet-400 border border-violet-500/20">
                <Key className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  AI Provider API Key Vault
                </h2>
                <p className="text-xs text-zinc-400">
                  Encrypted server-side credentials; keys are masked (<code className="text-violet-400">••••••••••••</code>) on client queries.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                savePartialConfig(
                  {
                    gemini_api_key: geminiKey,
                    openai_api_key: openaiKey,
                    deepseek_api_key: deepseekKey,
                    openrouter_api_key: openrouterKey,
                  },
                  "AI Provider Keys"
                )
              }
              disabled={savingSection === "AI Provider Keys"}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-violet-600/20 border border-violet-400/30 self-end md:self-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {savingSection === "AI Provider Keys" ? "Committing..." : "Commit API Keys"}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono flex items-center justify-between">
                <span>Google Gemini API Key</span>
                <Lock className="w-3 h-3 text-violet-400" />
              </label>
              <input
                type="password"
                placeholder="AIzaSy..."
                value={geminiKey}
                onChange={(e) => setGeminiKey(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-violet-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono flex items-center justify-between">
                <span>OpenAI API Key</span>
                <Lock className="w-3 h-3 text-violet-400" />
              </label>
              <input
                type="password"
                placeholder="sk-proj-..."
                value={openaiKey}
                onChange={(e) => setOpenaiKey(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-violet-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono flex items-center justify-between">
                <span>DeepSeek Engine API Key</span>
                <Lock className="w-3 h-3 text-violet-400" />
              </label>
              <input
                type="password"
                placeholder="sk-..."
                value={deepseekKey}
                onChange={(e) => setDeepseekKey(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-violet-500 outline-none"
              />
            </div>

            <div className="p-4 rounded-xl bg-zinc-950/80 border border-zinc-800/80 space-y-1.5">
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider font-mono flex items-center justify-between">
                <span>OpenRouter / Kimi API Key</span>
                <Lock className="w-3 h-3 text-violet-400" />
              </label>
              <input
                type="password"
                placeholder="sk-or-v1-..."
                value={openrouterKey}
                onChange={(e) => setOpenrouterKey(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-violet-500 outline-none"
              />
            </div>
          </div>
        </div>

        {/* 4. EMAIL SMTP SERVER VAULT */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20">
                <Mail className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Email SMTP Mail Server Gateway
                </h2>
                <p className="text-xs text-zinc-400">
                  Mail server credentials for sending OTP verification codes and password reset emails.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                savePartialConfig(
                  {
                    smtp_host: smtpHost,
                    smtp_port: Number(smtpPort),
                    smtp_user: smtpUser,
                    smtp_password: smtpPassword,
                    smtp_from_email: smtpFromEmail,
                  },
                  "SMTP Credentials"
                )
              }
              disabled={savingSection === "SMTP Credentials"}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-blue-600/20 border border-blue-400/30 self-end md:self-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {savingSection === "SMTP Credentials" ? "Committing..." : "Commit SMTP Credentials"}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">SMTP Host Server</label>
              <input
                type="text"
                placeholder="e.g. mail.spaceship.com"
                value={smtpHost}
                onChange={(e) => setSmtpHost(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-blue-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">SMTP Port</label>
              <input
                type="number"
                placeholder="587"
                value={smtpPort}
                onChange={(e) => setSmtpPort(Number(e.target.value))}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-blue-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Sender Email Address</label>
              <input
                type="email"
                placeholder="noreply@yourdomain.com"
                value={smtpFromEmail}
                onChange={(e) => setSmtpFromEmail(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm focus:border-blue-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">SMTP Auth User</label>
              <input
                type="text"
                placeholder="contact@yourdomain.com"
                value={smtpUser}
                onChange={(e) => setSmtpUser(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-blue-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">SMTP Auth Password</label>
              <input
                type="password"
                placeholder="••••••••••••"
                value={smtpPassword}
                onChange={(e) => setSmtpPassword(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-blue-500 outline-none"
              />
            </div>
          </div>
        </div>

        {/* 5. GOOGLE OAUTH CLIENT VAULT */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
                <Chrome className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Google 1-Tap OAuth Verification Vault
                </h2>
                <p className="text-xs text-zinc-400">
                  Google Client ID used to verify 1-Tap OAuth tokens sent by Flutter and Web clients.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                savePartialConfig(
                  {
                    google_client_id: googleClientId,
                  },
                  "Google Client ID"
                )
              }
              disabled={savingSection === "Google Client ID"}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-amber-600/20 border border-amber-400/30 self-end md:self-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {savingSection === "Google Client ID" ? "Committing..." : "Commit Google Client ID"}
            </button>
          </div>

          <div>
            <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Google OAuth Client ID</label>
            <input
              type="text"
              placeholder="1234567890-abcdef.apps.googleusercontent.com"
              value={googleClientId}
              onChange={(e) => setGoogleClientId(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-amber-500 outline-none"
            />
          </div>
        </div>

        {/* 6. CLOUD CDN (CLOUDINARY) VAULT */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                <Cloud className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Cloud CDN Image & GIF Storage (Cloudinary)
                </h2>
                <p className="text-xs text-zinc-400">
                  Configure Cloudinary keys for instant high-speed CDN avatar & media hosting. Fallback to local server storage if empty.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                savePartialConfig(
                  {
                    cloudinary_cloud_name: cloudName,
                    cloudinary_api_key: cdnApiKey,
                    cloudinary_api_secret: cdnApiSecret,
                  },
                  "Cloud CDN Storage"
                )
              }
              disabled={savingSection === "Cloud CDN Storage"}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-cyan-600/20 border border-cyan-400/30 self-end md:self-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {savingSection === "Cloud CDN Storage" ? "Committing..." : "Commit Cloud CDN Keys"}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Cloud Name</label>
              <input
                type="text"
                placeholder="e.g. dxy12345"
                value={cloudName}
                onChange={(e) => setCloudName(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-cyan-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">API Key</label>
              <input
                type="text"
                placeholder="e.g. 123456789012345"
                value={cdnApiKey}
                onChange={(e) => setCdnApiKey(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-cyan-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">API Secret</label>
              <input
                type="password"
                placeholder="••••••••••••"
                value={cdnApiSecret}
                onChange={(e) => setCdnApiSecret(e.target.value)}
                className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-mono focus:border-cyan-500 outline-none"
              />
            </div>
          </div>
        </div>

        {/* 6. DYNAMIC FREE VS VIP MODEL ROUTING */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
                <Cpu className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  Tier-Based AI Model Router
                </h2>
                <p className="text-xs text-zinc-400">
                  Dynamically route Free users to fast low-cost models and VIP Premium users to high-capacity models.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                savePartialConfig(
                  {
                    free_user_provider: freeProvider,
                    free_user_model: freeModel,
                    vip_user_provider: vipProvider,
                    vip_user_model: vipModel,
                  },
                  "AI Model Routes"
                )
              }
              disabled={savingSection === "AI Model Routes"}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-purple-600/20 border border-purple-400/30 self-end md:self-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {savingSection === "AI Model Routes" ? "Committing..." : "Commit Model Routes"}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Free Tier Router */}
            <div className="p-5 rounded-xl bg-zinc-950 border border-zinc-800 space-y-4">
              <div className="flex items-center gap-2">
                <span className="px-2.5 py-1 rounded-md text-xs font-mono font-bold bg-zinc-800 text-zinc-300 border border-zinc-700">
                  [ROUTE: FREE USER TIER]
                </span>
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">AI Provider</label>
                <select
                  value={freeProvider}
                  onChange={(e) => {
                    setFreeProvider(e.target.value);
                    setFreeModel(getAvailableModels(e.target.value)[0]);
                  }}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-semibold focus:border-purple-500 outline-none"
                >
                  {PROVIDER_OPTIONS.map((p) => (
                    <option key={p.id} value={p.id} className="bg-zinc-900 text-white">{p.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Active Target Model</label>
                <select
                  value={freeModel}
                  onChange={(e) => setFreeModel(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-cyan-400 text-sm font-mono font-bold focus:border-purple-500 outline-none"
                >
                  {getAvailableModels(freeProvider).map((m) => (
                    <option key={m} value={m} className="bg-zinc-900 text-white">{m}</option>
                  ))}
                </select>
              </div>
            </div>

            {/* VIP Premium Router */}
            <div className="p-5 rounded-xl bg-amber-500/5 border border-amber-500/30 space-y-4">
              <div className="flex items-center gap-2">
                <span className="px-3 py-1 rounded-md text-xs font-mono font-bold bg-amber-500/20 text-amber-400 border border-amber-500/40 flex items-center gap-1.5">
                  <Crown className="w-3.5 h-3.5 text-amber-400" /> [ROUTE: VIP PREMIUM TIER]
                </span>
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">AI Provider</label>
                <select
                  value={vipProvider}
                  onChange={(e) => {
                    setVipProvider(e.target.value);
                    setVipModel(getAvailableModels(e.target.value)[0]);
                  }}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-semibold focus:border-amber-500 outline-none"
                >
                  {PROVIDER_OPTIONS.map((p) => (
                    <option key={p.id} value={p.id} className="bg-zinc-900 text-white">{p.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Active Target Model</label>
                <select
                  value={vipModel}
                  onChange={(e) => setVipModel(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-amber-400 text-sm font-mono font-bold focus:border-amber-500 outline-none"
                >
                  {getAvailableModels(vipProvider).map((m) => (
                    <option key={m} value={m} className="bg-zinc-900 text-white">{m}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>
        </div>

        {/* 7. ADMOB & APP MONETIZATION CONTROLS */}
        <div className="p-6 rounded-2xl border border-zinc-800 bg-[#0E0E12]/90 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                <DollarSign className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white flex items-center gap-2 font-mono">
                  AdMob Advertising & Monetization Protocols
                </h2>
                <p className="text-xs text-zinc-400">
                  Manage remote AdMob unit identifiers and free user daily interaction caps.
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() =>
                savePartialConfig(
                  {
                    admob_enabled: admobEnabled,
                    ad_banner_unit_id: bannerId,
                    ad_interstitial_unit_id: interstitialId,
                    ad_rewarded_unit_id: rewardedId,
                    max_daily_free_messages: Number(maxFreeMsgs),
                    maintenance_mode: maintenanceMode,
                  },
                  "AdMob Settings"
                )
              }
              disabled={savingSection === "AdMob Settings"}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold font-mono transition-all shadow-lg shadow-emerald-600/20 border border-emerald-400/30 self-end md:self-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {savingSection === "AdMob Settings" ? "Committing..." : "Commit AdMob Settings"}
            </button>
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 rounded-xl bg-zinc-950/80 border border-zinc-800">
              <div>
                <span className="font-bold text-white block font-mono text-sm">AdMob SDK Integration State</span>
                <span className="text-xs text-zinc-400">Enable or suppress banner/interstitial ads in the mobile Flutter app.</span>
              </div>
              <Switch checked={admobEnabled} onChange={setAdmobEnabled} />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Banner Unit ID</label>
                <input
                  type="text"
                  value={bannerId}
                  onChange={(e) => setBannerId(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-emerald-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Interstitial Unit ID</label>
                <input
                  type="text"
                  value={interstitialId}
                  onChange={(e) => setInterstitialId(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-emerald-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Rewarded Video Unit ID</label>
                <input
                  type="text"
                  value={rewardedId}
                  onChange={(e) => setRewardedId(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-emerald-500 outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5 font-mono">Max Daily Free Messages Per User</label>
                <input
                  type="number"
                  value={maxFreeMsgs}
                  onChange={(e) => setMaxFreeMsgs(Number(e.target.value))}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm font-semibold font-mono focus:border-emerald-500 outline-none"
                />
              </div>

              <div className="flex items-center justify-between p-4 rounded-xl bg-rose-500/10 border border-rose-500/30">
                <div>
                  <span className="font-bold text-rose-400 block flex items-center gap-1.5 font-mono text-sm">
                    <ShieldAlert className="w-4 h-4 text-rose-400" /> Platform Maintenance Lockdown
                  </span>
                  <span className="text-xs text-rose-300/80">Rejects mobile traffic during backend schema upgrades.</span>
                </div>
                <Switch checked={maintenanceMode} onChange={setMaintenanceMode} />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Toast Notification */}
      <Toast
        message={toast?.msg || null}
        type={toast?.type || "success"}
        onClose={() => setToast(null)}
      />
    </div>
  );
}
