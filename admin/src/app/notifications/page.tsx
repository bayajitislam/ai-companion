"use client";

import { useEffect, useState } from "react";
import {
  notificationApi,
  NotificationAnalyticsResponse,
} from "@/lib/api";
import {
  Bell,
  Send,
  Radio,
  BarChart3,
  MousePointerClick,
  Users,
  CheckCircle2,
  AlertCircle,
  Smartphone,
  RefreshCw,
  Sparkles,
  Search,
  Layers,
} from "lucide-react";

export default function AdminNotificationsPage() {
  const [analytics, setAnalytics] = useState<NotificationAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Test Push Form State
  const [testEmail, setTestEmail] = useState("");
  const [testTitle, setTestTitle] = useState("Test Alert ⚡");
  const [testBody, setTestBody] = useState("This is a test push notification from Lashara Admin.");
  const [testTargetScreen, setTestTargetScreen] = useState("/chats");
  const [testSending, setTestSending] = useState(false);
  const [testSuccess, setTestSuccess] = useState<string | null>(null);

  // Broadcast Form State
  const [bTitle, setBTitle] = useState("Daily Energy Reset ⚡");
  const [bBody, setBBody] = useState("Your daily messages have reset! Open Lashara now to chat with your favorite companion.");
  const [bTargetScreen, setBTargetScreen] = useState("/chats");
  const [bSending, setBSending] = useState(false);
  const [bSuccess, setBSuccess] = useState<string | null>(null);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await notificationApi.getAnalytics();
      setAnalytics(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || err?.message || "Failed to load notification analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const handleSendTest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!testEmail.trim()) return;
    setTestSending(true);
    setTestSuccess(null);
    setError(null);
    try {
      const res = await notificationApi.sendTest({
        email: testEmail.trim(),
        title: testTitle.trim(),
        body: testBody.trim(),
        target_screen: testTargetScreen,
      });
      setTestSuccess(res.data.detail || "Test notification dispatched!");
    } catch (err: any) {
      setError(err.response?.data?.detail || err?.message || "Failed to send test push notification.");
    } finally {
      setTestSending(false);
    }
  };

  const handleBroadcast = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bTitle.trim() || !bBody.trim()) return;
    setBSending(true);
    setBSuccess(null);
    setError(null);
    try {
      const res = await notificationApi.broadcast({
        title: bTitle.trim(),
        body: bBody.trim(),
        target_screen: bTargetScreen,
      });
      setBSuccess(`Campaign '${res.data.title}' broadcasted to ${res.data.sent_count} active users!`);
      fetchAnalytics();
    } catch (err: any) {
      setError(err.response?.data?.detail || err?.message || "Failed to broadcast notification campaign.");
    } finally {
      setBSending(false);
    }
  };

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Header ───────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Push Notifications & Campaigns
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              FCM Engine
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Configure FCM device notifications, send targeted user test alerts, broadcast campaigns, and track click metrics.
          </p>
        </div>

        <button
          onClick={fetchAnalytics}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50 self-start md:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-500" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* ─── Top Shimmer Loading Progress Bar ─────────────────────────── */}
      {(loading || testSending || bSending) && (
        <div className="w-full h-1 bg-indigo-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-indigo-500 shimmer w-full" />
        </div>
      )}

      {/* ─── Firebase Status Banner ───────────────────────────────────── */}
      {analytics && (
        <div
          className={`rounded-2xl border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs ${
            analytics.firebase_configured
              ? "border-emerald-500/20 bg-emerald-500/5 text-emerald-600 dark:text-emerald-400"
              : "border-amber-500/20 bg-amber-500/5 text-amber-600 dark:text-amber-400"
          }`}
        >
          <div className="flex items-start sm:items-center gap-3">
            {analytics.firebase_configured ? (
              <CheckCircle2 className="w-5 h-5 shrink-0 text-emerald-500 mt-0.5 sm:mt-0" />
            ) : (
              <AlertCircle className="w-5 h-5 shrink-0 text-amber-500 mt-0.5 sm:mt-0" />
            )}
            <div>
              <p className="text-xs sm:text-sm font-bold font-mono">
                {analytics.firebase_configured
                  ? "Firebase FCM Credentials Active 🟢"
                  : "Firebase Credentials Not Configured ⚠️"}
              </p>
              <p className="text-[11px] opacity-80 mt-0.5">
                {analytics.firebase_configured
                  ? "Service account JSON key loaded. Real push notifications will be delivered to Android/iOS devices."
                  : 'Add FIREBASE_CREDENTIALS_PATH="firebase_credentials.json" in backend .env to send real push notifications.'}
              </p>
            </div>
          </div>
          <span
            className={`px-2.5 py-1 rounded-full text-[10px] font-mono font-bold uppercase shrink-0 border ${
              analytics.firebase_configured
                ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30"
                : "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30"
            }`}
          >
            {analytics.firebase_configured ? "Active Service" : "Simulated Mode"}
          </span>
        </div>
      )}

      {/* ─── Error Alert ──────────────────────────────────────────────── */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button onClick={fetchAnalytics} className="underline font-semibold">Retry</button>
        </div>
      )}

      {/* ─── Analytics KPI Metric Cards ───────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-[var(--muted)]">Total Campaigns</span>
            <Radio className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
            {analytics?.total_campaigns ?? 0}
          </div>
          <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
            Broadcast campaigns sent
          </span>
        </div>

        <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-[var(--muted)]">Notifications Sent</span>
            <Send className="w-4 h-4 text-amber-500" />
          </div>
          <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
            {analytics?.total_sent?.toLocaleString() ?? 0}
          </div>
          <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
            Delivered push alerts
          </span>
        </div>

        <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-[var(--muted)]">User Taps / Clicks</span>
            <MousePointerClick className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 font-mono">
            {analytics?.total_clicks?.toLocaleString() ?? 0}
          </div>
          <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
            Opens via notification
          </span>
        </div>

        <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-[var(--muted)]">Average CTR</span>
            <BarChart3 className="w-4 h-4 text-cyan-500" />
          </div>
          <div className="text-2xl font-bold text-cyan-600 dark:text-cyan-400 font-mono">
            {analytics?.average_ctr_percent ?? 0}%
          </div>
          <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
            Click-through engagement
          </span>
        </div>
      </div>

      {/* ─── Main Form Grid: Broadcast Builder & Test Form ─────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Broadcast Campaign Creator */}
        <div className="lg:col-span-2 space-y-6">
          <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
            <div className="flex items-center gap-3 pb-4 border-b border-[var(--border)]">
              <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20">
                <Radio className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm md:text-base font-bold text-[var(--foreground)]">
                  Broadcast Campaign to All Users
                </h3>
                <p className="text-xs text-[var(--muted)]">
                  Deliver custom push alert to all registered mobile device tokens.
                </p>
              </div>
            </div>

            {bSuccess && (
              <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-600 dark:text-emerald-400 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{bSuccess}</span>
              </div>
            )}

            <form onSubmit={handleBroadcast} className="space-y-4">
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Notification Title</label>
                <input
                  type="text"
                  value={bTitle}
                  onChange={(e) => setBTitle(e.target.value)}
                  placeholder="e.g. Daily Bonus ⚡"
                  required
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:border-indigo-500 outline-none transition-all"
                />
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Message Body</label>
                <textarea
                  rows={3}
                  value={bBody}
                  onChange={(e) => setBBody(e.target.value)}
                  placeholder="Notification content..."
                  required
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:border-indigo-500 outline-none transition-all"
                />
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Target Screen Destination (Deeplink)</label>
                <select
                  value={bTargetScreen}
                  onChange={(e) => setBTargetScreen(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:border-indigo-500 outline-none transition-all"
                >
                  <option value="/chats">Chats Screen (/chats)</option>
                  <option value="/profile">Profile Screen (/profile)</option>
                  <option value="/premium">VIP Upgrade Screen (/premium)</option>
                  <option value="/favorites">Favorites Screen (/favorites)</option>
                </select>
              </div>

              {/* Mobile Notification Lockscreen Live Preview */}
              <div className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-2">
                <div className="flex items-center gap-2 text-xs text-[var(--muted)] font-mono">
                  <Smartphone className="w-3.5 h-3.5 text-indigo-500" />
                  <span>Lockscreen Push Notification Simulator</span>
                </div>
                <div className="p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-1.5">
                      <div className="w-4 h-4 rounded-md bg-indigo-600 text-white flex items-center justify-center text-[9px] font-bold">L</div>
                      <span className="text-xs font-bold text-[var(--foreground)]">Lashara AI</span>
                    </div>
                    <span className="text-[10px] text-[var(--muted-soft)]">now</span>
                  </div>
                  <p className="text-xs font-bold text-[var(--foreground)] mt-1.5">{bTitle || "Notification Title"}</p>
                  <p className="text-xs text-[var(--muted)] line-clamp-2 mt-0.5">{bBody || "Message description..."}</p>
                </div>
              </div>

              <button
                type="submit"
                disabled={bSending}
                className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all flex items-center justify-center gap-2"
              >
                <Send className="w-3.5 h-3.5" />
                <span>{bSending ? "Broadcasting Campaign..." : "Broadcast Campaign Now 🚀"}</span>
              </button>
            </form>
          </div>
        </div>

        {/* Right 1 Col: Send Test Notification */}
        <div className="space-y-6">
          <div className="p-5 md:p-6 rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] space-y-5 shadow-xs">
            <div className="flex items-center gap-3 pb-4 border-b border-[var(--border)]">
              <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                <Send className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm md:text-base font-bold text-[var(--foreground)]">
                  Send Test Push
                </h3>
                <p className="text-xs text-[var(--muted)]">Target single user email</p>
              </div>
            </div>

            {testSuccess && (
              <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-600 dark:text-emerald-400 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{testSuccess}</span>
              </div>
            )}

            <form onSubmit={handleSendTest} className="space-y-3.5">
              <div className="space-y-1">
                <label className="block text-xs font-semibold text-[var(--foreground)]">User Email</label>
                <input
                  type="email"
                  value={testEmail}
                  onChange={(e) => setTestEmail(e.target.value)}
                  placeholder="user@example.com"
                  required
                  className="w-full px-3 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:border-amber-500 outline-none transition-all"
                />
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Title</label>
                <input
                  type="text"
                  value={testTitle}
                  onChange={(e) => setTestTitle(e.target.value)}
                  required
                  className="w-full px-3 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:border-amber-500 outline-none transition-all"
                />
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Body</label>
                <textarea
                  rows={2}
                  value={testBody}
                  onChange={(e) => setTestBody(e.target.value)}
                  required
                  className="w-full px-3 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:border-amber-500 outline-none transition-all"
                />
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Target Screen</label>
                <input
                  type="text"
                  value={testTargetScreen}
                  onChange={(e) => setTestTargetScreen(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:border-amber-500 outline-none transition-all"
                />
              </div>

              <button
                type="submit"
                disabled={testSending}
                className="w-full py-2 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all flex items-center justify-center gap-2"
              >
                <Send className="w-3.5 h-3.5" />
                <span>{testSending ? "Sending..." : "Send Test Push 📲"}</span>
              </button>
            </form>
          </div>
        </div>
      </div>

      {/* ─── Campaign History & Telemetry Table ────────────────────────── */}
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] p-5 md:p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm md:text-base font-bold text-[var(--foreground)]">
              Campaign History & Click Metrics
            </h3>
            <p className="text-xs text-[var(--muted)]">
              Past broadcast dispatches with open-rate and delivery tracking.
            </p>
          </div>
        </div>

        {loading ? (
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-12 rounded-xl bg-[var(--surface-input)] animate-pulse" />
            ))}
          </div>
        ) : (analytics?.campaigns.length ?? 0) === 0 ? (
          <div className="p-8 text-center text-xs text-[var(--muted)] border border-dashed border-[var(--border)] rounded-xl">
            No push notification campaigns sent yet.
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                <tr>
                  <th className="py-3 px-4">Title & Message</th>
                  <th className="py-3 px-4">Target Screen</th>
                  <th className="py-3 px-4 text-right">Sent</th>
                  <th className="py-3 px-4 text-right">Clicks</th>
                  <th className="py-3 px-4 text-right">CTR %</th>
                  <th className="py-3 px-4 text-right">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {analytics?.campaigns.map((c) => (
                  <tr key={c.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                    <td className="py-3 px-4">
                      <p className="font-bold text-[var(--foreground)]">{c.title}</p>
                      <p className="text-[11px] text-[var(--muted)] line-clamp-1">{c.body}</p>
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 rounded-md bg-[var(--surface-input)] border border-[var(--border)] text-[10px] font-mono text-[var(--muted)]">
                        {c.target_screen}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-bold text-[var(--foreground)]">
                      {c.sent_count.toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-bold text-emerald-600 dark:text-emerald-400">
                      {c.click_count.toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-bold text-cyan-600 dark:text-cyan-400">
                      {c.ctr_percent}%
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-[var(--muted-soft)]">
                      {new Date(c.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
