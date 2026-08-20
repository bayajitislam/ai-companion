"use client";

import { useEffect, useState } from "react";
import { api, AuditLog, BannedIP, SystemErrorLog } from "@/lib/api";
import Toast from "@/components/ui/Toast";
import { Skeleton } from "@/components/ui/Skeleton";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import {
  ShieldCheck, ShieldAlert, ShieldX, RefreshCw,
  Lock, Activity, AlertTriangle, Trash2, Filter,
} from "lucide-react";

type ActiveTab = "telemetry" | "audit" | "ip";

export default function SecurityLogsPage() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("telemetry");
  const [errorLogs,  setErrorLogs]  = useState<SystemErrorLog[]>([]);
  const [auditLogs,  setAuditLogs]  = useState<AuditLog[]>([]);
  const [bannedIps,  setBannedIps]  = useState<BannedIP[]>([]);
  const [loading,    setLoading]    = useState(true);
  const [toast,      setToast]      = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const [selectedErrorFilter, setSelectedErrorFilter] = useState<string>("all");

  // Clear all confirm dialog
  const [clearDialog, setClearDialog] = useState(false);
  const [clearLoading, setClearLoading] = useState(false);

  // IP Ban form
  const [newIp,      setNewIp]      = useState("");
  const [banReason,  setBanReason]  = useState("Manual security ban");
  const [banning,    setBanning]    = useState(false);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [resError, resAudit, resIps] = await Promise.allSettled([
        api.get("/admin/error-logs"),
        api.get("/admin/audit-logs"),
        api.get("/admin/banned-ips"),
      ]);
      if (resError.status  === "fulfilled") setErrorLogs(resError.value.data);
      if (resAudit.status  === "fulfilled") setAuditLogs(resAudit.value.data);
      if (resIps.status    === "fulfilled") setBannedIps(resIps.value.data);
    } catch (err) {
      console.error("Error fetching telemetry logs data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, []);

  const handleDeleteErrorLog = async (id: string) => {
    try {
      await api.delete(`/admin/error-logs/${id}`);
      setErrorLogs((prev) => prev.filter((e) => e.id !== id));
      setToast({ msg: "Error log record cleared.", type: "success" });
    } catch {
      setToast({ msg: "Failed to delete error record.", type: "error" });
    }
  };

  const handleClearAllErrorLogs = async () => {
    setClearLoading(true);
    try {
      await api.delete("/admin/error-logs");
      setErrorLogs([]);
      setToast({ msg: "All error telemetry records cleared.", type: "success" });
    } catch {
      setToast({ msg: "Failed to clear error records.", type: "error" });
    } finally {
      setClearLoading(false);
      setClearDialog(false);
    }
  };

  const handleBanIp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newIp.trim()) return;
    setBanning(true);
    try {
      const res = await api.post("/admin/banned-ips", {
        ip_address: newIp.trim(),
        reason: banReason.trim(),
      });
      setBannedIps((prev) => [res.data, ...prev.filter((i) => i.ip_address !== res.data.ip_address)]);
      setNewIp("");
      setToast({ msg: `IP Address ${res.data.ip_address} blocked successfully.`, type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to block IP.", type: "error" });
    } finally {
      setBanning(false);
    }
  };

  const handleUnbanIp = async (ipAddress: string) => {
    try {
      await api.delete(`/admin/banned-ips/${ipAddress}`);
      setBannedIps((prev) => prev.filter((i) => i.ip_address !== ipAddress));
      setToast({ msg: `IP Address ${ipAddress} unblocked.`, type: "success" });
    } catch {
      setToast({ msg: "Failed to unblock IP address.", type: "error" });
    }
  };

  const filteredErrorLogs = errorLogs.filter((err) => {
    if (selectedErrorFilter === "all")   return true;
    if (selectedErrorFilter === "ai")    return err.error_type.includes("ai_") || err.source.includes("AI");
    if (selectedErrorFilter === "smtp")  return err.error_type.includes("smtp") || err.source.includes("SMTP");
    if (selectedErrorFilter === "auth")  return err.error_type.includes("oauth") || err.source.includes("OAuth");
    if (selectedErrorFilter === "crash") return err.severity === "critical" || err.error_type === "system_crash";
    return true;
  });

  const tabs: { id: ActiveTab; label: string; icon: React.ReactNode; count: number }[] = [
    { id: "telemetry", label: "Error Logs",      icon: <AlertTriangle className="w-3.5 h-3.5" />, count: errorLogs.length },
    { id: "audit",     label: "Audit Trail",     icon: <Activity className="w-3.5 h-3.5" />,     count: auditLogs.length },
    { id: "ip",        label: "IP Defense",      icon: <ShieldX className="w-3.5 h-3.5" />,      count: bannedIps.length },
  ];

  const thClass = "px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500";
  const trClass = "hover:bg-[var(--table-row-hover)] transition-colors";

  return (
    <div className="space-y-6 w-full">
      <PageHeader
        title="Security & Audit"
        description="Real-time backend error logs, AI quota alerts, SMTP delivery failures, audit trail, and IP intrusion defense."
        eyebrow="Telemetry & Security Console"
        icon={<ShieldCheck className="w-5 h-5" />}
        actions={
          <Button
            variant="outline"
            loading={loading}
            icon={<RefreshCw className="w-3.5 h-3.5" />}
            onClick={fetchData}
          >
            Refresh
          </Button>
        }
      />

      {/* Tab Switcher */}
      <div className="flex items-center gap-1 p-1 rounded-xl bg-[var(--surface)] border border-[var(--border)] w-fit">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
              activeTab === tab.id
                ? "bg-indigo-600 text-white shadow-sm"
                : "text-zinc-400 hover:text-white hover:bg-zinc-800/60"
            }`}
          >
            {tab.icon}
            {tab.label}
            <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
              activeTab === tab.id ? "bg-white/20" : "bg-zinc-800 text-zinc-500"
            }`}>
              {tab.count}
            </span>
          </button>
        ))}
      </div>

      {/* ── TAB 1: ERROR TELEMETRY ───────────────────────────────────────── */}
      {activeTab === "telemetry" && (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden">
          {/* Section Header */}
          <div className="px-5 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[var(--border)]">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-rose-500/15 border border-rose-500/25 text-rose-400">
                <ShieldAlert className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">System Error Telemetry</h2>
                <p className="text-xs text-zinc-400 mt-0.5">Gemini API failures, SMTP errors, OAuth failures, runtime crashes.</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {/* Filter */}
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-900/60 border border-[var(--border)] text-xs">
                <Filter className="w-3 h-3 text-zinc-500" />
                <select
                  value={selectedErrorFilter}
                  onChange={(e) => setSelectedErrorFilter(e.target.value)}
                  className="bg-transparent text-zinc-300 font-medium outline-none cursor-pointer"
                >
                  <option value="all"   className="bg-zinc-900">All ({errorLogs.length})</option>
                  <option value="ai"    className="bg-zinc-900">AI & Quota</option>
                  <option value="smtp"  className="bg-zinc-900">SMTP</option>
                  <option value="auth"  className="bg-zinc-900">OAuth / Auth</option>
                  <option value="crash" className="bg-zinc-900">Critical Crashes</option>
                </select>
              </div>
              {errorLogs.length > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  icon={<Trash2 className="w-3 h-3" />}
                  onClick={() => setClearDialog(true)}
                  className="text-rose-400 hover:text-rose-300 hover:bg-rose-500/10 hover:border-rose-500/25"
                >
                  Clear All
                </Button>
              )}
            </div>
          </div>

          {loading ? (
            <div className="p-5 space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-4/5" />
            </div>
          ) : filteredErrorLogs.length === 0 ? (
            <EmptyState
              icon={<ShieldCheck className="w-5 h-5 text-emerald-400" />}
              title="No Error Logs"
              description={`No system errors recorded for filter "${selectedErrorFilter}". All systems operating cleanly.`}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)]">
                  <tr>
                    <th className={thClass}>Timestamp</th>
                    <th className={thClass}>Severity</th>
                    <th className={thClass}>Source</th>
                    <th className={thClass}>User</th>
                    <th className={thClass}>Message</th>
                    <th className={`${thClass} text-right`}>Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {filteredErrorLogs.map((log) => {
                    const isCritical = log.severity === "critical";
                    return (
                      <tr key={log.id} className={trClass}>
                        <td className="px-4 py-3 text-zinc-500 text-[11px] whitespace-nowrap">
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant={isCritical ? "destructive" : "warning"}>
                            {log.severity}
                          </Badge>
                        </td>
                        <td className="px-4 py-3 font-medium text-zinc-200 whitespace-nowrap">{log.source}</td>
                        <td className="px-4 py-3 text-zinc-400 text-[11px] whitespace-nowrap">
                          {log.user_email || "System"}
                        </td>
                        <td className="px-4 py-3 text-zinc-300 text-[11px] max-w-md break-words">{log.message}</td>
                        <td className="px-4 py-3 text-right">
                          <button
                            onClick={() => handleDeleteErrorLog(log.id)}
                            className="p-1.5 rounded-lg hover:bg-rose-500/15 text-zinc-500 hover:text-rose-400 transition-all"
                            aria-label="Delete error log"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ── TAB 2: AUDIT TRAIL ──────────────────────────────────────────── */}
      {activeTab === "audit" && (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden">
          <div className="px-5 py-4 flex items-center gap-3 border-b border-[var(--border)]">
            <div className="p-2 rounded-xl bg-indigo-500/15 border border-indigo-500/25 text-indigo-400">
              <Activity className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-white">Administrative Audit Log</h2>
              <p className="text-xs text-zinc-400 mt-0.5">Logged events for all config mutations, user privilege changes, and security actions.</p>
            </div>
          </div>

          {loading ? (
            <div className="p-5 space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : auditLogs.length === 0 ? (
            <EmptyState
              icon={<Activity className="w-5 h-5 text-zinc-500" />}
              title="No Audit Logs Yet"
              description="Administrative operations will automatically stream here."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)]">
                  <tr>
                    <th className={thClass}>Timestamp</th>
                    <th className={thClass}>Admin</th>
                    <th className={thClass}>Action</th>
                    <th className={thClass}>Target</th>
                    <th className={thClass}>Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {auditLogs.map((log) => (
                    <tr key={log.id} className={trClass}>
                      <td className="px-4 py-3 text-zinc-500 text-[11px] whitespace-nowrap">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 font-medium text-zinc-200">{log.admin_email}</td>
                      <td className="px-4 py-3">
                        <Badge variant="info">{log.action}</Badge>
                      </td>
                      <td className="px-4 py-3 text-zinc-400 text-[11px]">
                        {log.target_type ? `${log.target_type}: ${log.target_id || ""}` : "—"}
                      </td>
                      <td className="px-4 py-3 text-zinc-400 text-[11px]">{log.details || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ── TAB 3: IP DEFENSE ───────────────────────────────────────────── */}
      {activeTab === "ip" && (
        <div className="space-y-5">
          {/* IP Ban Form */}
          <div className="rounded-2xl border border-rose-500/25 bg-[var(--surface)] shadow-sm overflow-hidden">
            <div className="px-5 py-4 flex items-center gap-3 border-b border-rose-500/20">
              <div className="p-2 rounded-xl bg-rose-500/15 border border-rose-500/25 text-rose-400">
                <ShieldAlert className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">Block Malicious IP Address</h2>
                <p className="text-xs text-zinc-400 mt-0.5">FastAPI middleware will reject all requests from this IP with HTTP 403.</p>
              </div>
            </div>
            <div className="p-5">
              <form onSubmit={handleBanIp} className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="admin-label">Target IP Address</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. 192.168.1.100"
                    value={newIp}
                    onChange={(e) => setNewIp(e.target.value)}
                    className="admin-input"
                  />
                </div>
                <div>
                  <label className="admin-label">Reason</label>
                  <input
                    type="text"
                    placeholder="e.g. Rate limit abuse"
                    value={banReason}
                    onChange={(e) => setBanReason(e.target.value)}
                    className="admin-input"
                  />
                </div>
                <div className="flex items-end">
                  <Button
                    type="submit"
                    variant="destructive"
                    loading={banning}
                    icon={<Lock className="w-3.5 h-3.5" />}
                    className="w-full"
                  >
                    {banning ? "Blocking..." : "Execute IP Block"}
                  </Button>
                </div>
              </form>
            </div>
          </div>

          {/* Blocked IPs Table */}
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden">
            <div className="px-5 py-4 border-b border-[var(--border)]">
              <h2 className="text-sm font-semibold text-white">Blocked IP Addresses</h2>
              <p className="text-xs text-zinc-400 mt-0.5">{bannedIps.length} {bannedIps.length === 1 ? "address" : "addresses"} currently blocked.</p>
            </div>

            {loading ? (
              <div className="p-5"><Skeleton className="h-20 w-full" /></div>
            ) : bannedIps.length === 0 ? (
              <EmptyState
                icon={<ShieldCheck className="w-5 h-5 text-emerald-400" />}
                title="No Blocked IPs"
                description="No IP addresses are currently blocked. Your backend is accepting standard traffic."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)]">
                    <tr>
                      <th className={thClass}>Blocked IP</th>
                      <th className={thClass}>Reason</th>
                      <th className={thClass}>Blocked At</th>
                      <th className={`${thClass} text-right`}>Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {bannedIps.map((b) => (
                      <tr key={b.id} className={trClass}>
                        <td className="px-4 py-3 font-mono font-bold text-rose-400">{b.ip_address}</td>
                        <td className="px-4 py-3 text-zinc-300">{b.reason || "No reason specified"}</td>
                        <td className="px-4 py-3 text-zinc-500 text-[11px]">
                          {new Date(b.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleUnbanIp(b.ip_address)}
                            className="text-emerald-400 hover:bg-emerald-500/10 hover:border-emerald-500/25"
                          >
                            Unblock
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Clear All Confirm Dialog */}
      <ConfirmDialog
        isOpen={clearDialog}
        title="Clear All Error Logs"
        description="Are you sure you want to permanently clear all system error telemetry records? This action cannot be undone."
        confirmText="Clear All Logs"
        variant="danger"
        loading={clearLoading}
        onConfirm={handleClearAllErrorLogs}
        onClose={() => setClearDialog(false)}
      />

      <Toast
        message={toast?.msg ?? null}
        type={toast?.type}
        onClose={() => setToast(null)}
      />
    </div>
  );
}
