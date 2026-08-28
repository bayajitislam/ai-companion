"use client";

import { useEffect, useState, useCallback } from "react";
import { api, getApiBaseUrl, formatApiError } from "@/lib/api";
import {
  Bot,
  Lock,
  Mail,
  AlertCircle,
  ArrowRight,
  Eye,
  EyeOff,
  ShieldCheck,
  Chrome,
  Server,
  CheckCircle2,
  Settings2,
} from "lucide-react";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // API Connection State
  const [apiBaseUrl, setApiBaseUrl] = useState<string>("");
  const [showApiConfig, setShowApiConfig] = useState(false);
  const [customApiUrl, setCustomApiUrl] = useState("");
  const [serverOnline, setServerOnline] = useState<boolean | null>(null);

  const [googleClientId, setGoogleClientId] = useState<string | null>(
    process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "931299241646-2btvlb30ntqa6qe4aie4mhgcvop163ip.apps.googleusercontent.com"
  );

  useEffect(() => {
    const url = getApiBaseUrl();
    setApiBaseUrl(url);
    setCustomApiUrl(url);

    // Check server connectivity softly
    api
      .get("/config")
      .then(() => setServerOnline(true))
      .catch(() => setServerOnline(false));
  }, []);

  const handleSaveApiUrl = (newUrl: string) => {
    const cleaned = newUrl.trim().replace(/\/+$/, "");
    if (!cleaned) return;
    localStorage.setItem("api_base_url", cleaned);
    setApiBaseUrl(cleaned);
    setShowApiConfig(false);
    setError(null);
    window.location.reload();
  };

  const handleResetDefaultApi = () => {
    localStorage.removeItem("api_base_url");
    const defaultUrl = (
      process.env.NEXT_PUBLIC_API_BASE_URL ||
      process.env.NEXT_PUBLIC_API_URL ||
      "https://lashara.lotsofnetwork.com/api/v1"
    ).trim();
    setApiBaseUrl(defaultUrl);
    setShowApiConfig(false);
    window.location.reload();
  };

  const verifyAndStoreSuperuserToken = async (token: string) => {
    localStorage.setItem("admin_token", token);
    try {
      const meRes = await api.get("/auth/me");
      if (!meRes.data.is_superuser) {
        localStorage.removeItem("admin_token");
        localStorage.removeItem("admin_user");
        setError(`Access Denied: Account '${meRes.data.email}' lacks Superuser Admin credentials.`);
        return false;
      }
      localStorage.setItem("admin_user", JSON.stringify(meRes.data));
      window.location.href = "/";
      return true;
    } catch (err: any) {
      localStorage.removeItem("admin_token");
      localStorage.removeItem("admin_user");
      setError(formatApiError(err, "Could not verify Superuser status."));
      return false;
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const res = await api.post("/auth/login", {
        email: email.trim(),
        password: password,
      });
      const token = res.data.access_token;
      await verifyAndStoreSuperuserToken(token);
    } catch (err: any) {
      if (err.response?.status === 401 || err.response?.status === 400) {
        setError(err.response?.data?.detail || "Invalid email or password. Superuser privilege is required.");
      } else {
        setError(
          formatApiError(
            err,
            `Unable to connect to backend server at ${apiBaseUrl || "configured API"}. Please check service status.`
          )
        );
      }
    } finally {
      setLoading(false);
    }
  };

  // Google OAuth ID Token Callback Handler
  const handleGoogleCredentialResponse = useCallback(async (response: any) => {
    if (!response.credential) return;
    setGoogleLoading(true);
    setError(null);

    try {
      const res = await api.post("/auth/google", {
        id_token: response.credential,
      });
      const token = res.data.access_token;
      await verifyAndStoreSuperuserToken(token);
    } catch (err: any) {
      setError(err.response?.data?.detail || "OAuth verification failed or user lacks Superuser privileges.");
    } finally {
      setGoogleLoading(false);
    }
  }, []);

  // Safe manual Google Click Handler
  const handleGoogleClick = () => {
    setError(null);

    if (!googleClientId) {
      setError("Google Client ID is not configured yet in Config Vault.");
      return;
    }

    if (typeof window !== "undefined" && (window as any).google?.accounts?.id) {
      try {
        (window as any).google.accounts.id.initialize({
          client_id: googleClientId,
          callback: handleGoogleCredentialResponse,
        });

        (window as any).google.accounts.id.prompt((notification: any) => {
          if (notification.isNotDisplayed() || notification.isSkippedMoment()) {
            console.warn("Google One Tap notification state:", notification.getNotDisplayedReason?.() || notification.getSkippedReason?.());
          }
        });
      } catch (err: any) {
        console.error("GSI Prompt Error:", err);
      }
    } else {
      setError("Google Identity SDK is still initializing. Please wait a moment.");
    }
  };

  const renderGoogleButton = useCallback((clientId: string) => {
    if (typeof window === "undefined" || !(window as any).google?.accounts?.id) return;

    try {
      (window as any).google.accounts.id.initialize({
        client_id: clientId,
        callback: handleGoogleCredentialResponse,
      });

      const parent = document.getElementById("google-button-container");
      if (parent) {
        parent.innerHTML = "";
        (window as any).google.accounts.id.renderButton(parent, {
          theme: "filled_dark",
          size: "large",
          width: 320,
          text: "continue_with",
          shape: "pill",
        });
      }
    } catch (err) {
      console.warn("Could not render Google Sign-In button widget:", err);
    }
  }, [handleGoogleCredentialResponse]);

  useEffect(() => {
    let isMounted = true;

    const initGoogleAuth = async () => {
      const fallbackId = (
        process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID ||
        "931299241646-2btvlb30ntqa6qe4aie4mhgcvop163ip.apps.googleusercontent.com"
      ).trim();

      const loadGsiScript = (clientId: string) => {
        if (!(window as any).google?.accounts?.id) {
          const script = document.createElement("script");
          script.src = "https://accounts.google.com/gsi/client";
          script.async = true;
          script.defer = true;
          script.onload = () => {
            if (isMounted) renderGoogleButton(clientId);
          };
          document.body.appendChild(script);
        } else {
          if (isMounted) renderGoogleButton(clientId);
        }
      };

      if (fallbackId && fallbackId.includes(".apps.googleusercontent.com")) {
        setGoogleClientId(fallbackId);
        loadGsiScript(fallbackId);
      }

      try {
        const res = await api.get("/config");
        const rawClientId = res.data?.google_client_id || fallbackId;
        const cleanId = rawClientId?.trim();

        if (cleanId && cleanId.includes(".apps.googleusercontent.com") && !cleanId.startsWith("YOUR_GOOGLE")) {
          if (isMounted) {
            setGoogleClientId(cleanId);
            loadGsiScript(cleanId);
          }
        }
      } catch {
        // Silently tolerate if config service is unreachable on initial render
      }
    };

    initGoogleAuth();

    return () => {
      isMounted = false;
    };
  }, [renderGoogleButton]);

  return (
    <div className="min-h-screen bg-[var(--background)] flex flex-col items-center justify-center p-4 sm:p-6 relative overflow-hidden font-sans selection:bg-indigo-500/20 selection:text-indigo-600">
      {/* Subtle Ambient Background Gradients */}
      <div className="absolute top-1/4 left-1/3 w-96 h-96 bg-indigo-500/5 dark:bg-indigo-600/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/3 w-96 h-96 bg-purple-500/5 dark:bg-purple-600/10 rounded-full blur-3xl pointer-events-none" />

      <div className="p-6 sm:p-8 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] w-full max-w-sm sm:max-w-md space-y-6 shadow-xl relative z-10 transition-all">
        {/* Header Branding */}
        <div className="text-center space-y-2">
          <div className="w-11 h-11 sm:w-12 sm:h-12 rounded-xl bg-indigo-600 mx-auto flex items-center justify-center shadow-lg shadow-indigo-600/20 text-white">
            <Bot className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Lashara Admin Portal
            </h1>
            <p className="text-xs text-[var(--muted)] mt-1 flex items-center justify-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
              <span>Superuser Operations & Intelligence Console</span>
            </p>
          </div>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-start gap-2.5 animate-in">
            <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-500 mt-0.5" />
            <span className="leading-relaxed">{error}</span>
          </div>
        )}

        {/* Google OAuth Section */}
        <div className="space-y-3">
          <div id="google-button-container" className="w-full flex justify-center min-h-[44px]" />

          {!googleClientId && (
            <button
              type="button"
              onClick={handleGoogleClick}
              className="w-full py-2.5 px-4 rounded-xl bg-[var(--surface-input)] hover:bg-[var(--surface-hover)] border border-[var(--border)] text-[var(--foreground)] font-semibold text-xs flex items-center justify-center gap-2.5 transition-all shadow-xs"
            >
              <svg className="w-4 h-4" viewBox="0 0 24 24">
                <path
                  fill="#EA4335"
                  d="M12 5c1.6 0 3 .6 4.1 1.6l3.1-3.1C17.3 1.7 14.8 1 12 1 7.5 1 3.7 3.6 1.9 7.3l3.7 2.9C6.5 7.4 9 5 12 5z"
                />
                <path
                  fill="#4285F4"
                  d="M23.5 12.3c0-.8-.1-1.6-.2-2.3H12v4.5h6.5c-.3 1.5-1.1 2.8-2.4 3.7l3.7 2.9c2.2-2 3.7-5 3.7-8.8z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.6 14.8c-.2-.7-.4-1.5-.4-2.3s.2-1.6.4-2.3L1.9 7.3C.7 9.7 0 10.8 0 12.5s.7 2.8 1.9 5.2l3.7-2.9z"
                />
                <path
                  fill="#34A853"
                  d="M12 23c3.2 0 6-1.1 8-3l-3.7-2.9c-1.1.7-2.5 1.2-4.3 1.2-3 0-5.5-2.4-6.4-5.2L1.9 16C3.7 19.7 7.5 23 12 23z"
                />
              </svg>
              <span>Sign in with Google</span>
            </button>
          )}

          {googleLoading && (
            <div className="text-center text-xs text-indigo-500 font-medium flex items-center justify-center gap-2 pt-1">
              <Chrome className="w-3.5 h-3.5 animate-spin text-indigo-500" />
              Verifying Google credentials...
            </div>
          )}
        </div>

        {/* Clean Divider */}
        <div className="relative flex items-center justify-center my-3">
          <div className="border-t border-[var(--border)] w-full" />
          <span className="bg-[var(--surface-elevated)] px-3 text-[11px] font-medium text-[var(--muted)] whitespace-nowrap shrink-0">
            or continue with email
          </span>
          <div className="border-t border-[var(--border)] w-full" />
        </div>

        {/* Form Inputs with Optimized Icon & Hint Spacing */}
        <form onSubmit={handleLogin} className="space-y-4">
          <div className="space-y-1.5">
            <label className="block text-xs font-semibold text-[var(--foreground)]">
              Email Address
            </label>
            <div className="relative flex items-center">
              <Mail className="w-4 h-4 text-[var(--muted-soft)] absolute left-3 pointer-events-none shrink-0" />
              <input
                type="email"
                required
                autoComplete="email"
                placeholder="admin@lashara.ai"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-9 pr-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] placeholder:text-[var(--muted-soft)] text-xs sm:text-sm focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 outline-none transition-all"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="block text-xs font-semibold text-[var(--foreground)]">
              Password
            </label>
            <div className="relative flex items-center">
              <Lock className="w-4 h-4 text-[var(--muted-soft)] absolute left-3 pointer-events-none shrink-0" />
              <input
                type={showPassword ? "text" : "password"}
                required
                autoComplete="current-password"
                placeholder="••••••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-9 pr-10 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] placeholder:text-[var(--muted-soft)] text-xs sm:text-sm focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 outline-none transition-all"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-2.5 p-1 text-[var(--muted-soft)] hover:text-[var(--foreground)] transition-colors rounded-lg"
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-700 active:bg-indigo-800 text-white rounded-xl font-semibold text-xs sm:text-sm transition-all shadow-md shadow-indigo-500/20 flex items-center justify-center gap-2 disabled:opacity-50 mt-2 cursor-pointer"
          >
            <span>{loading ? "Signing In..." : "Sign In to Dashboard"}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        {/* API Server Endpoint Status & Quick Switcher */}
        <div className="pt-3 border-t border-[var(--border)] space-y-2">
          <div className="flex items-center justify-between text-[11px] text-[var(--muted)]">
            <div className="flex items-center gap-1.5 min-w-0">
              <span
                className={`w-2 h-2 rounded-full shrink-0 ${
                  serverOnline === true
                    ? "bg-emerald-500"
                    : serverOnline === false
                    ? "bg-rose-500"
                    : "bg-amber-500 animate-pulse"
                }`}
              />
              <span className="truncate max-w-[200px]" title={apiBaseUrl}>
                {apiBaseUrl ? new URL(apiBaseUrl).host : "Loading..."}
              </span>
            </div>
            <button
              type="button"
              onClick={() => setShowApiConfig(!showApiConfig)}
              className="hover:text-[var(--foreground)] text-indigo-500 flex items-center gap-1 shrink-0 font-medium transition-colors"
            >
              <Settings2 className="w-3 h-3" />
              <span>{showApiConfig ? "Hide" : "Server"}</span>
            </button>
          </div>

          {showApiConfig && (
            <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-2.5 text-xs animate-in">
              <span className="font-semibold text-[var(--foreground)] block">API Server Endpoint</span>
              <div className="flex gap-1.5">
                <input
                  type="text"
                  value={customApiUrl}
                  onChange={(e) => setCustomApiUrl(e.target.value)}
                  placeholder="https://lashara.lotsofnetwork.com/api/v1"
                  className="flex-1 px-2.5 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs font-mono outline-none"
                />
                <button
                  type="button"
                  onClick={() => handleSaveApiUrl(customApiUrl)}
                  className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-xs transition-colors shrink-0"
                >
                  Apply
                </button>
              </div>
              <div className="flex items-center justify-between pt-1 text-[10px]">
                <button
                  type="button"
                  onClick={() => handleSaveApiUrl("http://localhost:8000/api/v1")}
                  className="text-indigo-500 hover:underline"
                >
                  Use Localhost (:8000)
                </button>
                <button
                  type="button"
                  onClick={handleResetDefaultApi}
                  className="text-[var(--muted)] hover:underline"
                >
                  Reset Default
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
