"use client";

import { useState } from "react";
import {
  Check,
  Copy,
  CreditCard,
  Layers,
  Server,
  Smartphone,
} from "lucide-react";

export default function GooglePlayBillingDocsPage() {
  const [activeTab, setActiveTab] = useState<"endpoints" | "rtdn">("endpoints");
  const [copiedSnippet, setCopiedSnippet] = useState<string | null>(null);

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedSnippet(id);
    setTimeout(() => setCopiedSnippet(null), 2000);
  };

  const rtdnUrl = "https://api.yourdomain.com/api/v1/payments/google-play/rtdn";
  const verifyPayload = `{
  "product_id": "vip_monthly:vip-monthly-plan",
  "purchase_token": "google_play_purchase_token_from_billing_client"
}`;

  const statusResponse = `{
  "is_premium": true,
  "role_tier": "premium",
  "premium_until": "2026-09-22T16:00:00Z",
  "active_product_id": "vip_monthly:vip-monthly-plan",
  "status": "ACTIVE"
}`;

  return (
    <div className="space-y-6 max-w-7xl mx-auto animate-in fade-in duration-300">
      {/* Header Title Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-6 rounded-2xl bg-zinc-900/60 border border-zinc-800/80 backdrop-blur-md shadow-xl">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
            <CreditCard className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
              Direct Google Play Billing & RTDN Docs
            </h1>
            <p className="text-xs text-zinc-400 mt-1">
              Server-authoritative Google Play purchase verification, acknowledgement, and Pub/Sub RTDN webhook setup.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-zinc-950 p-1.5 rounded-xl border border-zinc-800/80 self-start md:self-auto">
          <button
            onClick={() => setActiveTab("endpoints")}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
              activeTab === "endpoints"
                ? "bg-indigo-600 text-white shadow-md"
                : "text-zinc-400 hover:text-white hover:bg-zinc-800/50"
            }`}
          >
            <Smartphone className="w-3.5 h-3.5" />
            <span>1. Flutter API Endpoints</span>
          </button>
          <button
            onClick={() => setActiveTab("rtdn")}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
              activeTab === "rtdn"
                ? "bg-indigo-600 text-white shadow-md"
                : "text-zinc-400 hover:text-white hover:bg-zinc-800/50"
            }`}
          >
            <Server className="w-3.5 h-3.5" />
            <span>2. Google Play RTDN Push URL</span>
          </button>
        </div>
      </div>

      {/* TAB 1: FLUTTER API ENDPOINTS */}
      {activeTab === "endpoints" && (
        <div className="space-y-6 animate-in fade-in duration-300">
          {/* Protocol Flow */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/60 space-y-1">
              <div className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest">Step 1</div>
              <h4 className="text-xs font-bold text-white">Login User</h4>
              <p className="text-[11px] text-zinc-400">Obtain <code className="text-indigo-300">user.id</code> & Bearer JWT token.</p>
            </div>
            <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/60 space-y-1">
              <div className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest">Step 2</div>
              <h4 className="text-xs font-bold text-white">Launch Play Billing</h4>
              <p className="text-[11px] text-zinc-400">Pass <code className="text-indigo-300">obfuscatedAccountId = user.id</code>.</p>
            </div>
            <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/60 space-y-1">
              <div className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest">Step 3</div>
              <h4 className="text-xs font-bold text-white">Verify & Acknowledge</h4>
              <p className="text-[11px] text-zinc-400">Call <code className="text-emerald-400">POST /api/v1/payments/google-play/verify</code>.</p>
            </div>
            <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/60 space-y-1">
              <div className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest">Step 4</div>
              <h4 className="text-xs font-bold text-white">Check VIP Status</h4>
              <p className="text-[11px] text-zinc-400">Call <code className="text-emerald-400">GET /api/v1/payments/subscription-status</code>.</p>
            </div>
          </div>

          {/* Endpoint 1: POST /api/v1/payments/google-play/verify */}
          <div className="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/60 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="px-2.5 py-1 rounded-md bg-emerald-500/20 text-emerald-400 font-mono text-xs font-bold border border-emerald-500/30">POST</span>
                <code className="text-sm font-bold text-white font-mono">/api/v1/payments/google-play/verify</code>
              </div>
              <span className="text-xs text-zinc-400 bg-zinc-800 px-3 py-1 rounded-lg">Requires Bearer Token</span>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400">Request Body Payload:</label>
              <pre className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 font-mono text-xs text-emerald-300 overflow-x-auto">
                {verifyPayload}
              </pre>
            </div>
          </div>

          {/* Endpoint 2: GET /api/v1/payments/subscription-status */}
          <div className="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/60 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="px-2.5 py-1 rounded-md bg-sky-500/20 text-sky-400 font-mono text-xs font-bold border border-sky-500/30">GET</span>
                <code className="text-sm font-bold text-white font-mono">/api/v1/payments/subscription-status</code>
              </div>
              <span className="text-xs text-zinc-400 bg-zinc-800 px-3 py-1 rounded-lg">Requires Bearer Token</span>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400">Success Response JSON:</label>
              <pre className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 font-mono text-xs text-sky-300 overflow-x-auto">
                {statusResponse}
              </pre>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: RTDN PUB/SUB PUSH URL */}
      {activeTab === "rtdn" && (
        <div className="space-y-6 animate-in fade-in duration-300">
          <div className="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/60 space-y-5">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-400" />
              Google Cloud Pub/Sub RTDN Push Endpoint Configuration
            </h2>

            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400">Configure Push Subscription Endpoint in Google Cloud Pub/Sub:</label>
              <div className="flex items-center gap-2 p-3 rounded-xl bg-zinc-950 border border-zinc-800 font-mono text-xs text-emerald-400 justify-between">
                <span>{rtdnUrl}?token=YOUR_RTDN_TOKEN</span>
                <button
                  onClick={() => copyToClipboard(rtdnUrl, "url")}
                  className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-400 hover:text-white transition-colors"
                >
                  {copiedSnippet === "url" ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400">Required Variables in backend/.env:</label>
              <pre className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 font-mono text-xs text-indigo-300 overflow-x-auto">
{`GOOGLE_PLAY_PACKAGE_NAME=com.lashara.ai
GOOGLE_PLAY_SERVICE_ACCOUNT_JSON={...}
GOOGLE_PLAY_RTDN_TOKEN=your_rtdn_secret_token_here`}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

