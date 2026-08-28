"use client";

import { useEffect, useState } from "react";
import { api, Report, reportApi } from "@/lib/api";
import {
  ShieldAlert,
  CheckCircle2,
  RefreshCw,
  Search,
  Filter,
  Eye,
  X,
  AlertTriangle,
  Clock,
  Check,
  Ban,
  UserX,
  MessageSquare,
} from "lucide-react";
import Toast from "@/components/ui/Toast";

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [search, setSearch] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);
  const [resolutionNotes, setResolutionNotes] = useState<string>("");
  const [actionLoading, setActionLoading] = useState(false);

  const fetchReports = async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, any> = {};
      if (statusFilter !== "all") params.status = statusFilter;
      const res = await reportApi.list(params);
      setReports(res.data || []);
    } catch (err: any) {
      if (err.response?.status === 403) {
        setError("Admin privileges required to view safety reports.");
      } else {
        setError("Failed to fetch safety reports. Check backend connection.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, [statusFilter]);

  const updateStatus = async (
    reportId: string,
    status: "pending" | "reviewed" | "resolved" | "dismissed"
  ) => {
    setActionLoading(true);
    try {
      await reportApi.update(reportId, {
        status,
        resolution_notes: resolutionNotes.trim() || undefined,
      });
      setReports((prev) =>
        prev.map((r) => (r.id === reportId ? { ...r, status } : r))
      );
      if (selectedReport && selectedReport.id === reportId) {
        setSelectedReport({ ...selectedReport, status });
      }
      setToast({ msg: `Report updated to ${status.toUpperCase()}.`, type: "success" });
    } catch {
      setToast({ msg: "Failed to update report status.", type: "error" });
    } finally {
      setActionLoading(false);
    }
  };

  const filteredReports = reports.filter((r) => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (
      r.reason.toLowerCase().includes(q) ||
      (r.details && r.details.toLowerCase().includes(q)) ||
      (r.user_id && r.user_id.toLowerCase().includes(q)) ||
      (r.character_id && r.character_id.toLowerCase().includes(q))
    );
  });

  const pendingCount = reports.filter((r) => r.status === "pending").length;

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}

      {/* ─── Header ───────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Safety & Moderation Queue
            </h1>
            {pendingCount > 0 && (
              <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 font-mono">
                {pendingCount} Pending Action
              </span>
            )}
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Review user-submitted safety flags, harassment reports, and inappropriate content moderation tickets.
          </p>
        </div>

        <button
          onClick={fetchReports}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50 self-start md:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-500" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* ─── Status Filter Tabs & Search ───────────────────────────────── */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-4">
        {/* Status Tabs */}
        <div className="flex items-center p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] gap-1 w-full md:w-auto overflow-x-auto">
          {[
            { id: "all", label: "All Reports" },
            { id: "pending", label: "Pending" },
            { id: "reviewed", label: "Investigating" },
            { id: "resolved", label: "Resolved" },
            { id: "dismissed", label: "Dismissed" },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setStatusFilter(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all whitespace-nowrap ${
                statusFilter === tab.id
                  ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                  : "text-[var(--muted)] hover:text-[var(--foreground)]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Search */}
        <div className="relative w-full md:w-72">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--muted-soft)]" />
          <input
            type="text"
            placeholder="Search reports..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:outline-none focus:border-indigo-500 transition-all"
          />
        </div>
      </div>

      {/* Error banner */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
          <button onClick={fetchReports} className="underline font-semibold">Retry</button>
        </div>
      )}

      {/* ─── Reports Table ────────────────────────────────────────────── */}
      <div className="rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border)] bg-[var(--table-header-bg)] text-[var(--muted)] font-medium">
                <th className="py-3 px-4">Ticket ID</th>
                <th className="py-3 px-4">Reason / Violation</th>
                <th className="py-3 px-4">Target Entity</th>
                <th className="py-3 px-4">Reporter</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Submitted</th>
                <th className="py-3 px-4 text-center">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {loading && reports.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-[var(--muted)]">
                    <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-indigo-500" />
                    Loading safety moderation queue...
                  </td>
                </tr>
              ) : filteredReports.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-[var(--muted)]">
                    <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2 opacity-80" />
                    <div className="font-semibold text-[var(--foreground)]">No Reports Found</div>
                    <p className="text-xs text-[var(--muted-soft)] mt-0.5">
                      No moderation tickets match the current filter selection.
                    </p>
                  </td>
                </tr>
              ) : (
                filteredReports.map((report) => {
                  const statusBg =
                    report.status === "pending"
                      ? "bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20"
                      : report.status === "reviewed"
                      ? "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20"
                      : report.status === "resolved"
                      ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
                      : "bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 border-zinc-500/20";

                  return (
                    <tr key={report.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                      <td className="py-3 px-4 font-mono font-medium text-[var(--foreground)]">
                        {report.id ? (report.id.length > 8 ? `${report.id.slice(0, 8)}...` : report.id) : "—"}
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-semibold text-[var(--foreground)] max-w-xs truncate">
                          {report.reason}
                        </div>
                        {report.details && (
                          <p className="text-[11px] text-[var(--muted-soft)] truncate max-w-xs">
                            {report.details}
                          </p>
                        )}
                      </td>
                      <td className="py-3 px-4 font-mono text-[var(--muted)]">
                        {report.character_id ? (
                          <span className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-500 border border-indigo-500/20 text-[10px]">
                            Char: {report.character_id.slice(0, 8)}
                          </span>
                        ) : report.message_id ? (
                          <span className="px-2 py-0.5 rounded bg-blue-500/10 text-blue-500 border border-blue-500/20 text-[10px]">
                            Msg: {report.message_id.slice(0, 8)}
                          </span>
                        ) : report.conversation_id ? (
                          <span className="px-2 py-0.5 rounded bg-purple-500/10 text-purple-500 border border-purple-500/20 text-[10px]">
                            Chat: {report.conversation_id.slice(0, 8)}
                          </span>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td className="py-3 px-4 font-mono text-[var(--muted)] truncate max-w-[120px]">
                        {report.user_id ? `${report.user_id.slice(0, 8)}...` : "Anonymous"}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border uppercase tracking-wider ${statusBg}`}>
                          {report.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-[var(--muted-soft)] font-mono">
                        {new Date(report.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <button
                          onClick={() => {
                            setSelectedReport(report);
                            setResolutionNotes("");
                          }}
                          className="p-1 rounded-md text-[var(--muted)] hover:text-indigo-500 hover:bg-indigo-500/10 transition-all"
                          title="Inspect Report Ticket"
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
      </div>

      {/* ─── Inspector & Moderation Drawer Modal ───────────────────────── */}
      {selectedReport && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-in">
          <div className="w-full max-w-xl rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xl p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div className="flex items-center gap-2">
                <ShieldAlert className="w-5 h-5 text-rose-500" />
                <h3 className="font-bold text-sm text-[var(--foreground)]">
                  Safety Report Inspector
                </h3>
              </div>
              <button
                onClick={() => setSelectedReport(null)}
                className="p-1 rounded-lg text-[var(--muted)] hover:text-[var(--foreground)]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-1">
                <span className="text-[10px] font-semibold text-[var(--muted-soft)] uppercase tracking-wider block">
                  Reported Reason
                </span>
                <p className="font-semibold text-sm text-[var(--foreground)]">{selectedReport.reason}</p>
                {selectedReport.details && (
                  <p className="text-xs text-[var(--muted)] mt-1">{selectedReport.details}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="p-2.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border-subtle)]">
                  <span className="text-[10px] text-[var(--muted)] block">Reported By User</span>
                  <span className="font-mono font-medium text-[var(--foreground)] truncate block">
                    {selectedReport.user_id || "Anonymous Guest"}
                  </span>
                </div>
                <div className="p-2.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border-subtle)]">
                  <span className="text-[10px] text-[var(--muted)] block">Current Status</span>
                  <span className="font-bold uppercase text-indigo-600 dark:text-indigo-400">
                    {selectedReport.status}
                  </span>
                </div>
              </div>

              {/* Resolution Notes Input */}
              <div className="space-y-1.5 pt-2">
                <label className="text-[11px] font-semibold text-[var(--foreground)]">
                  Moderator Action Notes
                </label>
                <textarea
                  rows={2}
                  value={resolutionNotes}
                  onChange={(e) => setResolutionNotes(e.target.value)}
                  placeholder="Add resolution explanation or internal audit note..."
                  className="w-full p-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:outline-none focus:border-indigo-500 transition-all"
                />
              </div>

              {/* Action Buttons */}
              <div className="pt-3 border-t border-[var(--border)] flex items-center justify-between gap-2 flex-wrap">
                <button
                  onClick={() => updateStatus(selectedReport.id, "dismissed")}
                  disabled={actionLoading}
                  className="px-3 py-1.5 rounded-xl bg-zinc-500/10 hover:bg-zinc-500/20 text-zinc-600 dark:text-zinc-400 font-semibold transition-all text-xs"
                >
                  Dismiss Report
                </button>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => updateStatus(selectedReport.id, "reviewed")}
                    disabled={actionLoading}
                    className="px-3 py-1.5 rounded-xl bg-amber-500/10 hover:bg-amber-500/20 text-amber-600 dark:text-amber-400 font-semibold transition-all text-xs"
                  >
                    Mark Investigating
                  </button>
                  <button
                    onClick={() => updateStatus(selectedReport.id, "resolved")}
                    disabled={actionLoading}
                    className="px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold transition-all text-xs shadow-xs"
                  >
                    Resolve Ticket
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
