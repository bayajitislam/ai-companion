"use client";

import { useEffect, useState } from "react";
import {
  paymentApi,
  AdminPaymentTransaction,
  AdminPaymentSummaryResponse,
} from "@/lib/api";
import {
  CreditCard,
  DollarSign,
  RotateCcw,
  CheckCircle,
  Search,
  Filter,
  RefreshCw,
  Eye,
  X,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";

export default function PaymentsPage() {
  const [transactions, setTransactions] = useState<AdminPaymentTransaction[]>([]);
  const [summary, setSummary] = useState<AdminPaymentSummaryResponse | null>(null);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [page, setPage] = useState<number>(1);
  const [limit] = useState<number>(20);

  // Filters
  const [search, setSearch] = useState<string>("");
  const [eventType, setEventType] = useState<string>("");
  const [status, setStatus] = useState<string>("");
  const [store, setStore] = useState<string>("");
  const [environment, setEnvironment] = useState<string>("ALL");

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedTx, setSelectedTx] = useState<AdminPaymentTransaction | null>(null);

  const fetchPayments = async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * limit;
      const params: Record<string, any> = { limit, offset };
      if (search.trim()) params.search = search.trim();
      if (eventType) params.event_type = eventType;
      if (status) params.status = status;
      if (store) params.store = store;
      if (environment !== "ALL") params.environment = environment;

      const [listRes, summaryRes] = await Promise.all([
        paymentApi.list(params),
        paymentApi.getSummary(environment),
      ]);

      setTransactions(listRes.data.items || []);
      setTotalCount(listRes.data.total || 0);
      setSummary(summaryRes.data);
    } catch (err: any) {
      console.error("Failed to load payment transactions:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to load payments from backend."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPayments();
  }, [page, eventType, status, store, environment]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchPayments();
  };

  const totalPages = Math.ceil(totalCount / limit) || 1;

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Page Header ──────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Payments & Financial Ledger
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 font-mono">
              Live Audited
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Complete transaction ledger for VIP subscriptions, renewals, and refunds.
          </p>
        </div>

        <button
          onClick={fetchPayments}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50 self-start md:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-500" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* ─── Summary Cards ────────────────────────────────────────────── */}
      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">Net Revenue</span>
              <DollarSign className="w-4 h-4 text-emerald-500" />
            </div>
            <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
              ${summary.net_revenue_usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
            <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
              After subtracting refund volume
            </span>
          </div>

          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">Gross Revenue</span>
              <CreditCard className="w-4 h-4 text-blue-500" />
            </div>
            <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
              ${summary.gross_revenue_usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
            <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
              {summary.total_transactions} total transactions
            </span>
          </div>

          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">Refunds Processed</span>
              <RotateCcw className="w-4 h-4 text-rose-500" />
            </div>
            <div className="text-2xl font-bold text-rose-600 dark:text-rose-400 font-mono">
              ${summary.refunds_usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
            <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
              {summary.refund_count} refunds granted
            </span>
          </div>

          <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-[var(--muted)]">Active VIPs</span>
              <CheckCircle className="w-4 h-4 text-amber-500" />
            </div>
            <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
              {summary.active_vip_count}
            </div>
            <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
              {summary.monthly_subscriptions_count} mo / {summary.yearly_subscriptions_count} yr
            </span>
          </div>
        </div>
      )}

      {/* ─── Search & Filters Bar ──────────────────────────────────────── */}
      <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs space-y-3">
        <form onSubmit={handleSearchSubmit} className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--muted-soft)]" />
            <input
              type="text"
              placeholder="Search by Transaction ID or User ID..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:outline-none focus:border-indigo-500 transition-all"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold transition-all shadow-xs"
          >
            Search
          </button>
        </form>

        <div className="flex items-center gap-2 flex-wrap pt-2 border-t border-[var(--border-subtle)] text-xs">
          <div className="flex items-center gap-1.5 text-[var(--muted)] font-medium mr-2">
            <Filter className="w-3.5 h-3.5" />
            <span>Filters:</span>
          </div>

          <select
            value={eventType}
            onChange={(e) => { setEventType(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="">All Events</option>
            <option value="INITIAL_PURCHASE">Initial Purchase</option>
            <option value="RENEWAL">Renewal</option>
            <option value="REFUND">Refund</option>
            <option value="NON_RENEWING_PURCHASE">Non-Renewing</option>
          </select>

          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="REFUND">REFUND</option>
            <option value="FAILED">FAILED</option>
          </select>

          <select
            value={store}
            onChange={(e) => { setStore(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="">All Stores</option>
            <option value="PLAY_STORE">Google Play</option>
            <option value="APP_STORE">Apple App Store</option>
            <option value="REVENUECAT">RevenueCat</option>
          </select>

          <select
            value={environment}
            onChange={(e) => { setEnvironment(e.target.value); setPage(1); }}
            className="px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none"
          >
            <option value="ALL">All Environments</option>
            <option value="PRODUCTION">Production Only</option>
            <option value="SANDBOX">Sandbox / Testing</option>
          </select>
        </div>
      </div>

      {/* ─── Transactions Table ────────────────────────────────────────── */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
          <button onClick={fetchPayments} className="underline font-semibold">Retry</button>
        </div>
      )}

      <div className="rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border)] bg-[var(--table-header-bg)] text-[var(--muted)] font-medium">
                <th className="py-3 px-4">Transaction ID</th>
                <th className="py-3 px-4">User</th>
                <th className="py-3 px-4">Product</th>
                <th className="py-3 px-4">Event</th>
                <th className="py-3 px-4 text-right">Amount</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Store</th>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {loading && transactions.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-12 text-center text-[var(--muted)]">
                    <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-indigo-500" />
                    Loading payment records...
                  </td>
                </tr>
              ) : transactions.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-12 text-center text-[var(--muted)]">
                    No payment transactions found matching the selected filters.
                  </td>
                </tr>
              ) : (
                transactions.map((tx) => {
                  const isRefund = tx.event_type === "REFUND" || tx.status === "REFUND";
                  const statusBg =
                    tx.status === "ACTIVE"
                      ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
                      : isRefund
                      ? "bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20"
                      : "bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 border-zinc-500/20";

                  return (
                    <tr key={tx.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                      <td className="py-3 px-4 font-mono font-medium text-[var(--foreground)]">
                        {tx.transaction_id ? (tx.transaction_id.length > 16 ? `${tx.transaction_id.slice(0, 16)}...` : tx.transaction_id) : "—"}
                      </td>
                      <td className="py-3 px-4">
                        <span className="font-mono text-[var(--muted)] truncate max-w-[120px] block" title={tx.user_id || undefined}>
                          {tx.user_email || (tx.user_id ? `${tx.user_id.slice(0, 8)}...` : "System / Guest")}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono font-medium text-[var(--foreground)]">
                        {tx.product_id}
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded-md text-[10px] font-mono bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)]">
                          {tx.event_type}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right font-mono font-bold">
                        {tx.amount_usd !== null && tx.amount_usd !== undefined ? (
                          <span className={isRefund ? "text-rose-500" : "text-emerald-600 dark:text-emerald-400"}>
                            {isRefund ? "-" : ""}${tx.amount_usd.toFixed(2)}
                          </span>
                        ) : (
                          <span className="text-[var(--muted-soft)] font-normal">—</span>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${statusBg}`}>
                          {tx.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-[var(--muted)]">
                        {tx.store}
                      </td>
                      <td className="py-3 px-4 text-[var(--muted-soft)] font-mono">
                        {tx.purchased_at ? new Date(tx.purchased_at).toLocaleDateString() : new Date(tx.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <button
                          onClick={() => setSelectedTx(tx)}
                          className="p-1 rounded-md text-[var(--muted)] hover:text-indigo-500 hover:bg-indigo-500/10 transition-all"
                          title="View Transaction Details"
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

        {/* ─── Pagination Controls ───────────────────────────────────── */}
        <div className="p-3 border-t border-[var(--border)] flex items-center justify-between text-xs text-[var(--muted)]">
          <span>
            Showing {transactions.length > 0 ? (page - 1) * limit + 1 : 0} to{" "}
            {Math.min(page * limit, totalCount)} of {totalCount} transactions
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
      {selectedTx && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-in">
          <div className="w-full max-w-lg rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xl p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-indigo-500" />
                <h3 className="font-bold text-sm text-[var(--foreground)]">
                  Transaction Audit Inspector
                </h3>
              </div>
              <button
                onClick={() => setSelectedTx(null)}
                className="p-1 rounded-lg text-[var(--muted)] hover:text-[var(--foreground)]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Record ID:</span>
                <span className="font-mono font-medium text-[var(--foreground)]">{selectedTx.id}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">User ID:</span>
                <span className="font-mono font-medium text-[var(--foreground)]">{selectedTx.user_id}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Transaction ID:</span>
                <span className="font-mono font-medium text-[var(--foreground)]">{selectedTx.transaction_id}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Product ID:</span>
                <span className="font-medium text-[var(--foreground)]">{selectedTx.product_id}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Amount (USD):</span>
                <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                  ${selectedTx.amount_usd?.toFixed(2) || "0.00"} {selectedTx.currency}
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Store / Environment:</span>
                <span className="font-medium text-[var(--foreground)]">
                  {selectedTx.store} ({selectedTx.environment})
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Purchased At:</span>
                <span className="font-mono text-[var(--foreground)]">{selectedTx.purchased_at || selectedTx.created_at}</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-[var(--muted)]">Expires At:</span>
                <span className="font-mono text-[var(--foreground)]">{selectedTx.expires_at || "Non-expiring / Lifetime"}</span>
              </div>
            </div>

            <div className="pt-3 border-t border-[var(--border)] flex justify-end">
              <button
                onClick={() => setSelectedTx(null)}
                className="px-4 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs font-semibold text-[var(--foreground)] hover:bg-[var(--border)] transition-all"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
