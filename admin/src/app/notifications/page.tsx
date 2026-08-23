"use client";

import { useEffect, useState } from "react";
import {
  notificationApi,
  NotificationAnalyticsResponse,
  NotificationCampaign,
} from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import {
  Bell,
  Send,
  Radio,
  BarChart3,
  MousePointerClick,
  Users,
  CheckCircle2,
  AlertCircle,
  ExternalLink,
  Sparkles,
  Smartphone,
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
      setError(err?.message || "Failed to load notification analytics.");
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
      setError(err?.message || "Failed to send test push notification.");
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
      setError(err?.message || "Failed to broadcast notification campaign.");
    } finally {
      setBSending(false);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      <PageHeader
        title="Push Notifications & Campaign Manager"
        description="Configure FCM device notifications, send targeted user test alerts, broadcast campaigns, and track click metrics."
      />

      {/* Firebase Status Banner */}
      {analytics && (
        <div className={`rounded-xl border p-4 flex items-center justify-between gap-4 ${
          analytics.firebase_configured
            ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
            : "border-amber-500/30 bg-amber-500/10 text-amber-300"
        }`}>
          <div className="flex items-center gap-3">
            {analytics.firebase_configured ? (
              <CheckCircle2 className="w-5 h-5 flex-shrink-0 text-emerald-400" />
            ) : (
              <AlertCircle className="w-5 h-5 flex-shrink-0 text-amber-400" />
            )}
            <div>
              <p className="text-sm font-bold">
                {analytics.firebase_configured
                  ? "Firebase FCM Credentials Active 🟢"
                  : "Firebase Credentials Not Configured ⚠️"}
              </p>
              <p className="text-xs opacity-80 mt-0.5">
                {analytics.firebase_configured
                  ? "Service account JSON key loaded. Real push notifications will be delivered to Android/iOS devices."
                  : "Add FIREBASE_CREDENTIALS_PATH=\"firebase_credentials.json\" to backend .env to send real push notifications."}
              </p>
            </div>
          </div>
          <span className={`px-2.5 py-1 rounded-full text-xs font-mono font-bold uppercase ${
            analytics.firebase_configured ? "bg-emerald-500/20 text-emerald-300" : "bg-amber-500/20 text-amber-300"
          }`}>
            {analytics.firebase_configured ? "Active" : "Simulated"}
          </span>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-red-300 flex items-center gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Analytics KPI Metric Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-xl">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-white/50 uppercase tracking-wider">Total Campaigns</span>
            <Radio className="w-5 h-5 text-indigo-400" />
          </div>
          <p className="mt-3 text-2xl font-bold text-white">{analytics?.total_campaigns ?? 0}</p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-xl">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-white/50 uppercase tracking-wider">Notifications Sent</span>
            <Send className="w-5 h-5 text-amber-400" />
          </div>
          <p className="mt-3 text-2xl font-bold text-white">{analytics?.total_sent.toLocaleString() ?? 0}</p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-xl">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-white/50 uppercase tracking-wider">User Taps / Clicks</span>
            <MousePointerClick className="w-5 h-5 text-emerald-400" />
          </div>
          <p className="mt-3 text-2xl font-bold text-white">{analytics?.total_clicks.toLocaleString() ?? 0}</p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-xl">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-white/50 uppercase tracking-wider">Average CTR</span>
            <BarChart3 className="w-5 h-5 text-sky-400" />
          </div>
          <p className="mt-3 text-2xl font-bold text-white">{analytics?.average_ctr_percent ?? 0}%</p>
        </div>
      </div>

      {/* Main Form Grid: Broadcast Builder & Test Form */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left Column: Broadcast Campaign Creator (2 Cols) */}
        <div className="lg:col-span-2 space-y-6">
          <div className="rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur-xl">
            <div className="flex items-center gap-3 mb-6">
              <div className="p-2.5 rounded-xl bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">
                <Radio className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-white">Broadcast Campaign to All Users</h3>
                <p className="text-xs text-white/50">Send custom notification to all registered device tokens</p>
              </div>
            </div>

            {bSuccess && (
              <div className="mb-5 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-3.5 text-emerald-300 text-sm flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                <span>{bSuccess}</span>
              </div>
            )}

            <form onSubmit={handleBroadcast} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-white/70 mb-1">Notification Title</label>
                <input
                  type="text"
                  value={bTitle}
                  onChange={(e) => setBTitle(e.target.value)}
                  placeholder="e.g. Daily Bonus ⚡"
                  required
                  className="w-full rounded-xl border border-white/10 bg-black/40 px-4 py-2.5 text-sm text-white placeholder-white/30 focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-white/70 mb-1">Message Body</label>
                <textarea
                  rows={3}
                  value={bBody}
                  onChange={(e) => setBBody(e.target.value)}
                  placeholder="Notification content..."
                  required
                  className="w-full rounded-xl border border-white/10 bg-black/40 px-4 py-2.5 text-sm text-white placeholder-white/30 focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-white/70 mb-1">Target Screen Destination (Deeplink)</label>
                <select
                  value={bTargetScreen}
                  onChange={(e) => setBTargetScreen(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-black/40 px-4 py-2.5 text-sm text-white focus:border-indigo-500 focus:outline-none"
                >
                  <option value="/chats">Chats Screen (/chats)</option>
                  <option value="/profile">Profile Screen (/profile)</option>
                  <option value="/premium">VIP Upgrade Screen (/premium)</option>
                  <option value="/favorites">Favorites Screen (/favorites)</option>
                </select>
              </div>

              {/* Mobile Notification Lockscreen Live Preview */}
              <div className="mt-4 rounded-xl border border-white/10 bg-black/50 p-4">
                <div className="flex items-center gap-2 mb-2 text-xs text-white/40 font-mono">
                  <Smartphone className="w-3.5 h-3.5" />
                  <span>Lockscreen Push Notification Preview</span>
                </div>
                <div className="rounded-lg bg-white/10 p-3 border border-white/10">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-indigo-300">Lashara AI</span>
                    <span className="text-[10px] text-white/40">now</span>
                  </div>
                  <p className="text-sm font-semibold text-white mt-1">{bTitle || "Title"}</p>
                  <p className="text-xs text-white/70 line-clamp-2 mt-0.5">{bBody || "Message body..."}</p>
                </div>
              </div>

              <div className="pt-2">
                <Button
                  type="submit"
                  disabled={bSending}
                  className="w-full justify-center bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-2.5 rounded-xl transition"
                >
                  {bSending ? "Broadcasting..." : "Broadcast Campaign Now 🚀"}
                </Button>
              </div>
            </form>
          </div>
        </div>

        {/* Right Column: Send Test Notification (1 Col) */}
        <div className="space-y-6">
          <div className="rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur-xl">
            <div className="flex items-center gap-3 mb-6">
              <div className="p-2.5 rounded-xl bg-amber-500/20 text-amber-400 border border-amber-500/30">
                <Send className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-white">Send Test Push</h3>
                <p className="text-xs text-white/50">Target single user email</p>
              </div>
            </div>

            {testSuccess && (
              <div className="mb-4 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-3 text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                <span>{testSuccess}</span>
              </div>
            )}

            <form onSubmit={handleSendTest} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-white/70 mb-1">User Email</label>
                <input
                  type="email"
                  value={testEmail}
                  onChange={(e) => setTestEmail(e.target.value)}
                  placeholder="user@example.com"
                  required
                  className="w-full rounded-xl border border-white/10 bg-black/40 px-3.5 py-2 text-sm text-white placeholder-white/30 focus:border-amber-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-white/70 mb-1">Title</label>
                <input
                  type="text"
                  value={testTitle}
                  onChange={(e) => setTestTitle(e.target.value)}
                  required
                  className="w-full rounded-xl border border-white/10 bg-black/40 px-3.5 py-2 text-sm text-white focus:border-amber-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-white/70 mb-1">Body</label>
                <textarea
                  rows={2}
                  value={testBody}
                  onChange={(e) => setTestBody(e.target.value)}
                  required
                  className="w-full rounded-xl border border-white/10 bg-black/40 px-3.5 py-2 text-sm text-white focus:border-amber-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-white/70 mb-1">Target Screen</label>
                <input
                  type="text"
                  value={testTargetScreen}
                  onChange={(e) => setTestTargetScreen(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-black/40 px-3.5 py-2 text-sm text-white focus:border-amber-500 focus:outline-none"
                />
              </div>

              <Button
                type="submit"
                disabled={testSending}
                className="w-full justify-center bg-amber-600 hover:bg-amber-500 text-white font-semibold py-2 rounded-xl transition"
              >
                {testSending ? "Sending..." : "Send Test Push 📲"}
              </Button>
            </form>
          </div>
        </div>
      </div>

      {/* Campaign History & Telemetry Table */}
      <div className="rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur-xl">
        <h3 className="text-lg font-bold text-white mb-4">Campaign History & Click Metrics</h3>

        {loading ? (
          <p className="text-sm text-white/50">Loading campaign analytics...</p>
        ) : (analytics?.campaigns.length ?? 0) === 0 ? (
          <p className="text-sm text-white/40 py-6 text-center">No push notification campaigns sent yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-white/80">
              <thead className="border-b border-white/10 text-xs font-semibold text-white/40 uppercase">
                <tr>
                  <th className="py-3 px-4">Title & Message</th>
                  <th className="py-3 px-4">Target Screen</th>
                  <th className="py-3 px-4">Sent</th>
                  <th className="py-3 px-4">Clicks</th>
                  <th className="py-3 px-4">CTR %</th>
                  <th className="py-3 px-4">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {analytics?.campaigns.map((c) => (
                  <tr key={c.id} className="hover:bg-white/5 transition">
                    <td className="py-3.5 px-4">
                      <p className="font-semibold text-white">{c.title}</p>
                      <p className="text-xs text-white/50 line-clamp-1">{c.body}</p>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="inline-flex items-center gap-1 rounded-md bg-indigo-500/20 px-2 py-1 text-xs font-mono text-indigo-300">
                        {c.target_screen}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-semibold">{c.sent_count}</td>
                    <td className="py-3.5 px-4 text-emerald-400 font-semibold">{c.click_count}</td>
                    <td className="py-3.5 px-4 text-amber-300 font-bold">{c.ctr_percent}%</td>
                    <td className="py-3.5 px-4 text-xs text-white/40">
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
