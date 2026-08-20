"use client";

import { useEffect, useState } from "react";
import { api, Report } from "@/lib/api";
import { ShieldAlert, CheckCircle2, RefreshCw } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { LoadingState } from "@/components/ui/LoadingState";
import Toast from "@/components/ui/Toast";

function reportStatusVariant(status: string) {
  switch (status) {
    case "pending":   return "pending"   as const;
    case "resolved":  return "resolved"  as const;
    case "dismissed": return "dismissed" as const;
    case "reviewed":  return "reviewed"  as const;
    default:          return "muted"     as const;
  }
}

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState<string | null>(null);
  const [toast,   setToast]   = useState<{ msg: string; type: "success" | "error" } | null>(null);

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
        setError("Failed to fetch safety reports. Check backend connection.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchReports(); }, []);

  const updateStatus = async (
    reportId: string,
    status: "pending" | "reviewed" | "resolved" | "dismissed"
  ) => {
    try {
      await api.put(`/admin/reports/${reportId}`, { status });
      setReports((prev) =>
        prev.map((r) => (r.id === reportId ? { ...r, status } : r))
      );
    } catch {
      setToast({ msg: "Failed to update report status.", type: "error" });
    }
  };

  return (
    <div className="space-y-6 w-full">
      <PageHeader
        title="Safety Reports"
        description="Review user-submitted content safety flags, persona violation reports, and moderation tickets."
        eyebrow="Safety Content Moderation Queue"
        icon={<ShieldAlert className="w-5 h-5" />}
        actions={
          <Button
            variant="outline"
            loading={loading}
            icon={<RefreshCw className="w-3.5 h-3.5" />}
            onClick={fetchReports}
          >
            Refresh
          </Button>
        }
      />

      {/* Error banner */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/25 text-rose-400 text-xs flex items-start gap-2">
          <ShieldAlert className="w-4 h-4 flex-shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Content */}
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden">
        {loading ? (
          <LoadingState message="Loading moderation reports..." />
        ) : reports.length === 0 ? (
          <EmptyState
            icon={<CheckCircle2 className="w-5 h-5 text-emerald-400" />}
            title="No Pending Reports"
            description="All user feedback channels are clear of violations."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)]">
                <tr>
                  <th className="px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500">Report ID</th>
                  <th className="px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500">Violation Reason</th>
                  <th className="px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500">Details</th>
                  <th className="px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500">Status</th>
                  <th className="px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500">Date</th>
                  <th className="px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                    <td className="px-4 py-3 font-mono text-indigo-400 text-[11px]">
                      {r.id.substring(0, 8)}…
                    </td>
                    <td className="px-4 py-3 font-medium text-zinc-200">{r.reason}</td>
                    <td className="px-4 py-3 text-zinc-400 max-w-xs truncate">{r.details || "—"}</td>
                    <td className="px-4 py-3">
                      <Badge variant={reportStatusVariant(r.status)}>
                        {r.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-zinc-500 text-[11px]">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <Button
                          variant="success"
                          size="sm"
                          onClick={() => updateStatus(r.id, "resolved")}
                        >
                          Resolve
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => updateStatus(r.id, "dismissed")}
                        >
                          Dismiss
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Toast
        message={toast?.msg ?? null}
        type={toast?.type}
        onClose={() => setToast(null)}
      />
    </div>
  );
}
