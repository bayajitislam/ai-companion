"use client";

import { useEffect, useState, useCallback } from "react";
import { api } from "@/lib/api";
import { Bot, Lock, Mail, AlertCircle, ArrowRight, Eye, EyeOff, ShieldCheck, Chrome, Terminal } from "lucide-react";
import CyberBackground from "@/components/ui/CyberBackground";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [googleClientId, setGoogleClientId] = useState<string | null>(
    process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "931299241646-2btvlb30ntqa6qe4aie4mhgcvop163ip.apps.googleusercontent.com"
  );

  const verifyAndStoreSuperuserToken = async (token: string) => {
    localStorage.setItem("admin_token", token);
    try {
      const meRes = await api.get("/auth/me");
      if (!meRes.data.is_superuser) {
        localStorage.removeItem("admin_token");
        setError(`[ACCESS_DENIED]: Account '${meRes.data.email}' lacks Superuser Admin credentials.`);
        return false;
      }
      window.location.href = "/";
      return true;
    } catch (err) {
      localStorage.removeItem("admin_token");
      setError("[AUTHORIZATION_FAILURE]: Could not verify Superuser status.");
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
        setError(err.response?.data?.detail || "[AUTHENTICATION_FAILED]: Invalid email or password. Superuser privilege is required.");
      } else {
        setError("[NETWORK_ERROR]: Unable to connect to FastAPI backend server. Verify service status.");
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
      setError(err.response?.data?.detail || "[GOOGLE_AUTH_FAILED]: OAuth verification failed or user lacks Superuser privileges.");
    } finally {
      setGoogleLoading(false);
    }
  }, []);

  // Safe manual Google Click Handler
  const handleGoogleClick = () => {
    setError(null);

    if (!googleClientId) {
      setError("[OAUTH_CONFIG_NOTICE]: Google Client ID is not configured yet in Config Vault. Set 'google_client_id' in Remote Config to enable Google Sign-In.");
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
            console.warn("Google One Tap prompt notification state:", notification.getNotDisplayedReason?.() || notification.getSkippedReason?.());
          }
        });
      } catch (err: any) {
        console.error("GSI Prompt Error:", err);
      }
    } else {
      setError("[GSI_SDK_LOADING]: Google Identity SDK is still initializing. Please wait a moment.");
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
          width: 340,
          text: "continue_with",
          shape: "pill",
        });
      }
    } catch (err) {
      console.error("Failed to render Google button widget", err);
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

      // 1. Immediately initialize with available fallback client ID
      if (fallbackId && fallbackId.includes(".apps.googleusercontent.com")) {
        setGoogleClientId(fallbackId);
        loadGsiScript(fallbackId);
      }

      // 2. Fetch live remote configuration from backend vault
      try {
        const res = await api.get("/config");
        const rawClientId = res.data.google_client_id || fallbackId;
        const cleanId = rawClientId?.trim();

        if (cleanId && cleanId.includes(".apps.googleusercontent.com") && !cleanId.startsWith("YOUR_GOOGLE")) {
          if (isMounted) {
            setGoogleClientId(cleanId);
            setError((prev) => (prev?.includes("OAUTH_CONFIG_NOTICE") ? null : prev));
            loadGsiScript(cleanId);
          }
        }
      } catch (err) {
        console.error("Failed to load Google Auth config", err);
      }
    };

    initGoogleAuth();

    return () => {
      isMounted = false;
    };
  }, [renderGoogleButton]);

  return (
    <div className="min-h-screen bg-[#09090B] flex items-center justify-center p-4 relative overflow-hidden font-mono selection:bg-cyan-500/30 selection:text-cyan-200">
      {/* Animated Matrix Code Rain Background */}
      <CyberBackground />

      {/* Ambience Glow */}
      <div className="absolute top-1/4 left-1/3 w-96 h-96 bg-cyan-600/10 rounded-full blur-3xl pointer-events-none"></div>
      <div className="absolute bottom-1/4 right-1/3 w-96 h-96 bg-purple-600/10 rounded-full blur-3xl pointer-events-none"></div>

      <div className="p-8 md:p-10 rounded-3xl bg-[#0E0E12]/95 border border-cyan-500/30 w-full max-w-md space-y-6 shadow-2xl shadow-cyan-500/10 relative z-10 backdrop-blur-md">
        {/* Header Branding */}
        <div className="text-center space-y-3">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-cyan-600 via-indigo-600 to-purple-600 mx-auto flex items-center justify-center shadow-xl shadow-cyan-500/20 border border-cyan-400/40">
            <Bot className="w-9 h-9 text-white" />
          </div>
          <div>
            <div className="flex items-center justify-center gap-1.5 text-[10px] font-bold text-cyan-400 uppercase tracking-widest mb-1">
              <Terminal className="w-3.5 h-3.5 text-cyan-400" />
              <span>[RESTRICTED_ACCESS // SUPERUSER_ONLY]</span>
            </div>
            <h1 className="text-2xl font-black text-white tracking-tight font-mono">Cybersecurity Vault Portal</h1>
            <p className="text-xs text-zinc-400 mt-1 flex items-center justify-center gap-1.5 font-sans">
              <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
              <span>Lashara AI Infrastructure Gatekeeper</span>
            </p>
          </div>
        </div>

        {error && (
          <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2.5">
            <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        {/* Google OAuth Section */}
        <div className="space-y-3">
          {/* Official Google GSI Button Widget Container */}
          <div id="google-button-container" className="w-full flex justify-center min-h-[44px]" />

          {/* Backup Cyber Google Click Trigger Button if Widget is Initializing */}
          {!googleClientId && (
            <button
              type="button"
              onClick={handleGoogleClick}
              className="w-full py-3 px-4 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-white font-bold text-xs flex items-center justify-center gap-3 transition-all shadow-md group"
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
              <span className="whitespace-nowrap">Sign in with Google</span>
            </button>
          )}

          {googleLoading && (
            <div className="text-center text-xs text-cyan-400 font-mono flex items-center justify-center gap-2">
              <Chrome className="w-4 h-4 animate-spin text-cyan-400" />
              Authenticating Google OAuth credentials...
            </div>
          )}
        </div>

        {/* High-Tech Single-Line Divider */}
        <div className="relative flex items-center justify-center my-4">
          <div className="border-t border-zinc-800 w-full" />
          <span className="bg-[#0E0E12] px-3 text-[10px] uppercase font-mono font-bold text-zinc-400 tracking-widest whitespace-nowrap shrink-0">
            OR LOGIN WITH CREDS
          </span>
          <div className="border-t border-zinc-800 w-full" />
        </div>

        <form onSubmit={handleLogin} className="space-y-4 font-mono">
          <div>
            <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5">
              Administrator Email
            </label>
            <div className="relative">
              <Mail className="w-4 h-4 text-zinc-500 absolute left-3.5 top-3.5" />
              <input
                type="email"
                required
                autoComplete="email"
                placeholder="admin@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-[#14141A] border border-zinc-800 text-cyan-200 text-xs font-mono focus:border-cyan-500 outline-none transition-all placeholder-zinc-600"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5">
              Access Key Password
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-zinc-500 absolute left-3.5 top-3.5" />
              <input
                type={showPassword ? "text" : "password"}
                required
                autoComplete="current-password"
                placeholder="••••••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-10 pr-10 py-2.5 rounded-xl bg-[#14141A] border border-zinc-800 text-cyan-200 text-xs font-mono focus:border-cyan-500 outline-none transition-all placeholder-zinc-600"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3.5 top-3.5 text-zinc-500 hover:text-zinc-300 transition-colors"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-cyan-600 hover:bg-cyan-500 active:bg-cyan-700 text-white rounded-xl font-bold text-xs transition-all shadow-lg shadow-cyan-600/20 border border-cyan-400/30 flex items-center justify-center gap-2 mt-2"
          >
            <span>{loading ? "AUTHENTICATING_ADMIN..." : "AUTHENTICATE & ENTER VAULT"}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <div className="pt-4 border-t border-zinc-800/80 text-center">
          <p className="text-[10px] text-zinc-500 font-mono">
            Protected by FastAPI JWT & Superuser Server-Side Authorization Guards.
          </p>
        </div>
      </div>
    </div>
  );
}
