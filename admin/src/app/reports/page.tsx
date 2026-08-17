"use client";

import { useEffect, useState } from "react";
import { api, Report } from "@/lib/api";
import { ShieldAlert, CheckCircle2, RefreshCw, Terminal, AlertTriangle } from "lucide-react";

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchReports = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/admin/reports");
      setReports(res.data);
    } catch (err: any) {
      if (err.response?.status === 403) {
        setError("Admin privileges required to view safety reports.");
      } else {
        setError("Failed to fetch reports.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const updateStatus = async (reportId: string, status: "pending" | "reviewed" | "resolved" | "dismissed") => {
    try {
      await api.put(`/admin/reports/${reportId}`, { status });
      setReports((prev) =>
        prev.map((r) => (r.id === reportId ? { ...r, status } : r))
      );
    } catch (err) {
      alert("Failed to update status.");
    }
  };

  return (
    <div className="space-y-8 w-full">
      {/* Title Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-6">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider mb-1">
            <Terminal className="w-4 h-4 text-cyan-500" />
            <span>Safety Content Moderation Queue</span>
          </div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center gap-3">
            <ShieldAlert className="w-8 h-8 text-rose-400" />
            Platform Content Safety & Moderation
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Review user-submitted content safety flags, persona violation reports, and moderation tickets.
          </p>
        </div>
        <button
          onClick={fetchReports}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 text-zinc-200 text-xs font-mono font-bold transition-all shadow-md self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh Moderation Feed
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-mono font-bold">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-zinc-500 py-12 text-center font-mono text-xs">Loading moderation tickets...</div>
      ) : reports.length === 0 ? (
        <div className="p-12 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 text-center text-zinc-400 shadow-xl">
          <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto mb-3" />
          <p className="font-bold text-white font-mono">Zero Pending Moderation Reports</p>
          <p className="text-xs text-zinc-500 mt-1 font-mono">All user feedback channels are clear of violations.</p>
        </div>
      ) : (
        <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 space-y-4 shadow-xl">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-zinc-950 font-bold uppercase text-zinc-400 border-b border-zinc-800">
                <tr>
                  <th className="px-4 py-3">Report ID</th>
                  <th className="px-4 py-3">Violation Reason</th>
                  <th className="px-4 py-3">Telemetry Details</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/80">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-zinc-900/60 transition-colors">
                    <td className="px-4 py-3 font-bold text-cyan-400">{r.id.substring(0, 8)}...</td>
                    <td className="px-4 py-3 font-semibold text-white">{r.reason}</td>
                    <td className="px-4 py-3 text-zinc-400 max-w-xs truncate">{r.details || "N/A"}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold ${
                          r.status === "pending"
                            ? "bg-amber-500/20 text-amber-400 border border-amber-500/40"
                            : r.status === "resolved"
                            ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/40"
                            : "bg-zinc-800 text-zinc-400"
                        }`}
                      >
                        [{r.status.toUpperCase()}]
                      </span>
                    </td>
                    <td className="px-4 py-3 text-zinc-400 text-[11px]">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <button
                        onClick={() => updateStatus(r.id, "resolved")}
                        className="px-3 py-1.5 rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-bold transition-all"
                      >
                        Resolve Ticket
                      </button>
                      <button
                        onClick={() => updateStatus(r.id, "dismissed")}
                        className="px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-zinc-400 border border-zinc-800 text-xs font-bold transition-all"
                      >
                        Dismiss
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
