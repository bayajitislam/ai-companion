"use client";

import { useEffect, useState } from "react";
import {
  subscriptionApi,
  AdminSubscriptionItem,
  AdminSubscriptionSummaryResponse,
} from "@/lib/api";
import {
  Crown,
  Calendar,
  RefreshCw,
  Search,
  Filter,
  CheckCircle,
  Clock,
  Eye,
  X,
  ChevronLeft,
  ChevronRight,
  TrendingUp,
  AlertTriangle,
  User,
  ShieldCheck,
} from "lucide-react";

export default function SubscriptionsPage() {
  const [subscriptions, setSubscriptions] = useState<AdminSubscriptionItem[]>([]);
  const [summary, setSummary] = useState<AdminSubscriptionSummaryResponse | null>(null);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [page, setPage] = useState<number>(1);
  const [limit] = useState<number>(20);

  // Filters
  const [search, setSearch] = useState<string>("" );
  const [status, setStatus] = useState<string>("");
  const [productId, setProductId] = useState<string>("");
  const [store, setStore] = useState<string>("");
  const [environment, setEnvironment] = useState<string>("ALL");

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedSub, setSelectedSub] = useState<AdminSubscriptionItem | null>(null);

  const fetchSubscriptions = async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * limit;
      const params: Record<string, any> = { limit, offset };
      if (search.trim()) params.search = search.trim();
      if (status) params.status = status;
      if (productId) params.product_id = productId;
      if (store) params.store = store;
      if (environment !== "ALL") params.environment = environment;

      const [listResult, summaryResult] = await Promise.allSettled([
        subscriptionApi.list(params),
        subscriptionApi.getSummary(environment),
      ]);

      if (listResult.status === "fulfilled") {
        setSubscriptions(listResult.value.data.items || []);
        setTotalCount(listResult.value.data.total || 0);
      } else {
        console.error("Subscriptions list error:", listResult.reason);
        const errMsg =
          listResult.reason?.response?.data?.detail ||
          listResult.reason?.message ||
          "Failed to load VIP subscriptions.";
        setError(typeof errMsg === "string" ? errMsg : JSON.stringify(errMsg));
      }

      if (summaryResult.status === "fulfilled") {
        setSummary(summaryResult.value.data);
      }
    } catch (err: any) {
      console.error("Failed to load subscriptions:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to load VIP subscriptions."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSubscriptions();
  }, [page, status, productId, store, environment]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchSubscriptions();
  };

  const totalPages = Math.ceil(totalCount / limit) || 1;

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Header ───────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              VIP Subscriptions
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 font-mono">
              Entitlements Vault
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Active VIP memberships, renewals, expirations, and subscriber retention.
          </p>
        </div>

        <button
          onClick={fetchSubscriptions}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50 self-start md:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-amber-500" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* ─── Top Shimmer Loading Progress Bar ─────────────────────────── */}
      {loading && (
        <div className="w-full h-1 bg-amber-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-amber-500 via-yellow-400 to-amber-500 shimmer w-full" />
        </div>
      )}

      {/* ─── Summary Cards ────────────────────────────────────────────── */}
      {summary ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">Active VIP Subscribers</span>
              <Crown className="w-4 h-4 text-amber-500" />
            </div>
            <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
              {summary.active_vip_count.toLocaleString()}
            </div>
            <span className="text-[11px] text-emerald-600 dark:text-emerald-400 mt-1 flex items-center gap-1 font-medium">
              <TrendingUp className="w-3 h-3" />
              {summary.vip_growth_rate_pct.toFixed(1)}% monthly growth
            </span>
          </div>

          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">Monthly Plans</span>
              <Calendar className="w-4 h-4 text-indigo-500" />
            </div>
            <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
              {summary.monthly_subscriptions_count.toLocaleString()}
            </div>
            <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
              Recurring 30-day VIP billing
            </span>
          </div>

          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">Yearly Plans</span>
              <Crown className="w-4 h-4 text-emerald-500" />
            </div>
            <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
              {summary.yearly_subscriptions_count.toLocaleString()}
            </div>
            <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
              Annual VIP memberships
            </span>
          </div>

          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">New VIPs (30d)</span>
              <CheckCircle className="w-4 h-4 text-blue-500" />
            </div>
            <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
              +{summary.new_vip_30d.toLocaleString()}
            </div>
            <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
              +{summary.new_vip_today} joined today
            </span>
          </div>
        </div>
      ) : loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] h-24 animate-pulse" />
          ))}
        </div>
      ) : null}

      {/* ─── Search & Filters Bar ──────────────────────────────────────── */}
      <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs space-y-3">
        <form onSubmit={handleSearchSubmit} className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--muted-soft)]" />
            <input
              type="text"
              placeholder="Search by User ID, Email, or Name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:outline-none focus:border-indigo-500 transition-all"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold transition-all shadow-xs"
          >
            Filter
          </button>
        </form>

        <div className="flex items-center gap-2 flex-wrap pt-2 border-t border-[var(--border-subtle)] text-xs">
          <div className="flex items-center gap-1.5 text-[var(--muted)] font-medium mr-2">
            <Filter className="w-3.5 h-3.5" />
            <span>Filters:</span>
          </div>

          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="CANCELLED">CANCELLED</option>
            <option value="EXPIRED">EXPIRED</option>
          </select>

          <select
            value={productId}
            onChange={(e) => { setProductId(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="">All Plans</option>
            <option value="vip_monthly:vip-monthly-plan">Monthly Plan (vip-monthly-plan)</option>
            <option value="vip_monthly:vip-yearly">Yearly Plan (vip-yearly)</option>
            <option value="vip_monthly">Monthly Plan (vip_monthly)</option>
            <option value="vip_yearly">Yearly Plan (vip_yearly)</option>
          </select>

          <select
            value={store}
            onChange={(e) => { setStore(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="">All Stores</option>
            <option value="PLAY_STORE">Google Play</option>
            <option value="APP_STORE">Apple App Store</option>
          </select>

          <select
            value={environment}
            onChange={(e) => { setEnvironment(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="ALL">All Environments</option>
            <option value="PRODUCTION">Production</option>
            <option value="SANDBOX">Sandbox</option>
          </select>
        </div>
      </div>

      {/* ─── Table ────────────────────────────────────────────────────── */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button onClick={fetchSubscriptions} className="underline font-semibold">Retry</button>
        </div>
      )}

      <div className={`rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs overflow-hidden transition-opacity duration-300 ${loading ? "opacity-75" : "opacity-100"}`}>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border)] bg-[var(--table-header-bg)] text-[var(--muted)] font-medium">
                <th className="py-3 px-4">User</th>
                <th className="py-3 px-4">Plan / Product</th>
                <th className="py-3 px-4">Store</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Purchased</th>
                <th className="py-3 px-4">Expires</th>
                <th className="py-3 px-4 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {loading && subscriptions.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-[var(--muted)]">
                    <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-amber-500" />
                    Loading subscriptions...
                  </td>
                </tr>
              ) : subscriptions.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-[var(--muted)]">
                    No subscriptions found.
                  </td>
                </tr>
              ) : (
                subscriptions.map((sub) => {
                  const isActive = sub.status === "ACTIVE";
                  const statusBg = isActive
                    ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
                    : sub.status === "CANCELLED"
                    ? "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20"
                    : "bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20";

                  return (
                    <tr key={sub.user_id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <div className="w-7 h-7 rounded-full bg-amber-500/10 text-amber-500 flex items-center justify-center font-bold text-[10px] shrink-0 border border-amber-500/20">
                            {sub.user_email ? sub.user_email[0].toUpperCase() : "U"}
                          </div>
                          <div>
                            <span className="font-mono text-[var(--foreground)] font-medium truncate max-w-[160px] block" title={sub.user_id}>
                              {sub.user_email || (sub.user_id ? `${sub.user_id.slice(0, 8)}...` : "Unknown")}
                            </span>
                            {sub.user_full_name && (
                              <span className="text-[10px] text-[var(--muted-soft)] block">{sub.user_full_name}</span>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-4 font-mono font-medium text-[var(--foreground)]">
                        <span className="flex items-center gap-1.5">
                          <Crown className="w-3.5 h-3.5 text-amber-500 shrink-0" />
                          <span>{sub.plan_name || sub.product_id || "VIP"}</span>
                        </span>
                      </td>
                      <td className="py-3 px-4 text-[var(--muted)]">
                        {sub.store || "Direct / Server"}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${statusBg}`}>
                          {sub.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-[var(--muted-soft)] font-mono">
                        {sub.purchased_at ? new Date(sub.purchased_at).toLocaleDateString() : "—"}
                      </td>
                      <td className="py-3 px-4 text-[var(--muted-soft)] font-mono">
                        {sub.expires_at ? new Date(sub.expires_at).toLocaleDateString() : "Lifetime / Permanent"}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <button
                          onClick={() => setSelectedSub(sub)}
                          className="p-1 rounded-md text-[var(--muted)] hover:text-amber-500 hover:bg-amber-500/10 transition-all"
                          title="View Subscription"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* ─── Pagination ────────────────────────────────────────────── */}
        <div className="p-3 border-t border-[var(--border)] flex items-center justify-between text-xs text-[var(--muted)]">
          <span>
            Showing {subscriptions.length > 0 ? (page - 1) * limit + 1 : 0} to{" "}
            {Math.min(page * limit, totalCount)} of {totalCount} subscriptions
          </span>
          <div className="flex items-center gap-1.5">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1 || loading}
              className="p-1.5 rounded-lg border border-[var(--border)] hover:bg-[var(--surface-input)] disabled:opacity-40 transition-all"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="px-2 font-mono font-medium text-[var(--foreground)]">
              Page {page} / {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages || loading}
              className="p-1.5 rounded-lg border border-[var(--border)] hover:bg-[var(--surface-input)] disabled:opacity-40 transition-all"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* ─── Details Modal ────────────────────────────────────────────── */}
      {selectedSub && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-in">
          <div className="w-full max-w-lg rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xl p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div className="flex items-center gap-2">
                <Crown className="w-5 h-5 text-amber-500" />
                <h3 className="font-bold text-sm text-[var(--foreground)]">
                  VIP Subscription Details
                </h3>
              </div>
              <button
                onClick={() => setSelectedSub(null)}
                className="p-1 rounded-lg text-[var(--muted)] hover:text-[var(--foreground)]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">User Email:</span>
                <span className="font-medium text-[var(--foreground)]">{selectedSub.user_email || "N/A"}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">User ID:</span>
                <span className="font-mono font-medium text-[var(--foreground)]">{selectedSub.user_id}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Product / Plan:</span>
                <span className="font-medium text-[var(--foreground)]">{selectedSub.plan_name || selectedSub.product_id || "VIP"}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Store / Environment:</span>
                <span className="font-medium text-[var(--foreground)]">{selectedSub.store || "Direct"} ({selectedSub.environment || "PRODUCTION"})</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Entitlement Status:</span>
                <span className="font-bold text-emerald-600 dark:text-emerald-400">{selectedSub.status}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Latest Transaction ID:</span>
                <span className="font-mono text-[var(--foreground)]">{selectedSub.latest_transaction_id || "—"}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Original Transaction ID:</span>
                <span className="font-mono text-[var(--foreground)]">{selectedSub.original_transaction_id || "—"}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Purchased At:</span>
                <span className="font-mono text-[var(--foreground)]">
                  {selectedSub.purchased_at ? new Date(selectedSub.purchased_at).toLocaleString() : "—"}
                </span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-[var(--muted)]">Expires At:</span>
                <span className="font-mono text-[var(--foreground)]">
                  {selectedSub.expires_at ? new Date(selectedSub.expires_at).toLocaleString() : "Lifetime / Permanent"}
                </span>
              </div>
            </div>

            <div className="pt-3 border-t border-[var(--border)] flex justify-end">
              <button
                onClick={() => setSelectedSub(null)}
                className="px-4 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs font-semibold text-[var(--foreground)] hover:bg-[var(--border)] transition-all"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
