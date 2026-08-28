"use client";

import { useEffect, useState } from "react";
import { api, AuditLog, BannedIP, SystemErrorLog } from "@/lib/api";
import Toast from "@/components/ui/Toast";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import {
  ShieldCheck,
  ShieldAlert,
  ShieldX,
  RefreshCw,
  Lock,
  Activity,
  AlertTriangle,
  Trash2,
  Filter,
  Eye,
  X,
  Search,
  CheckCircle2,
  Info,
} from "lucide-react";

type ActiveTab = "telemetry" | "audit" | "ip";

export default function SecurityLogsPage() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("telemetry");
  const [errorLogs, setErrorLogs] = useState<SystemErrorLog[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [bannedIps, setBannedIps] = useState<BannedIP[]>([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const [selectedErrorFilter, setSelectedErrorFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  // Inspect Modal
  const [selectedError, setSelectedError] = useState<SystemErrorLog | null>(null);

  // Clear all confirm dialog
  const [clearDialog, setClearDialog] = useState(false);
  const [clearLoading, setClearLoading] = useState(false);

  // IP Ban form
  const [newIp, setNewIp] = useState("");
  const [banReason, setBanReason] = useState("Manual security ban");
  const [banning, setBanning] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [resError, resAudit, resIps] = await Promise.allSettled([
        api.get("/admin/error-logs"),
        api.get("/admin/audit-logs"),
        api.get("/admin/banned-ips"),
      ]);
      if (resError.status === "fulfilled") setErrorLogs(resError.value.data);
      if (resAudit.status === "fulfilled") setAuditLogs(resAudit.value.data);
      if (resIps.status === "fulfilled") setBannedIps(resIps.value.data);
    } catch (err) {
      console.error("Error fetching telemetry logs data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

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
    const matchesFilter =
      selectedErrorFilter === "all" ||
      (selectedErrorFilter === "ai" && (err.error_type.includes("ai_") || err.source.includes("AI"))) ||
      (selectedErrorFilter === "smtp" && (err.error_type.includes("smtp") || err.source.includes("SMTP"))) ||
      (selectedErrorFilter === "auth" && (err.error_type.includes("oauth") || err.source.includes("OAuth"))) ||
      (selectedErrorFilter === "crash" && (err.severity === "critical" || err.error_type === "system_crash"));

    const matchesSearch =
      !searchQuery.trim() ||
      err.source.toLowerCase().includes(searchQuery.toLowerCase()) ||
      err.message.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (err.user_email && err.user_email.toLowerCase().includes(searchQuery.toLowerCase()));

    return matchesFilter && matchesSearch;
  });

  const filteredAuditLogs = auditLogs.filter((log) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      log.admin_email.toLowerCase().includes(q) ||
      log.action.toLowerCase().includes(q) ||
      (log.details && log.details.toLowerCase().includes(q))
    );
  });

  const tabs: { id: ActiveTab; label: string; icon: React.ComponentType<{ className?: string }>; count: number }[] = [
    { id: "telemetry", label: "Error Logs", icon: AlertTriangle, count: errorLogs.length },
    { id: "audit", label: "Audit Trail", icon: Activity, count: auditLogs.length },
    { id: "ip", label: "IP Defense", icon: ShieldX, count: bannedIps.length },
  ];

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Header ───────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Security & Audit Logs
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 font-mono">
              Telemetry Vault
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Real-time backend error logs, AI quota alerts, SMTP delivery failures, superuser audit trail, and IP intrusion defense.
          </p>
        </div>

        <button
          onClick={fetchData}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50 self-start md:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-500" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* ─── Top Shimmer Loading Progress Bar ─────────────────────────── */}
      {loading && (
        <div className="w-full h-1 bg-rose-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-rose-500 via-amber-400 to-rose-500 shimmer w-full" />
        </div>
      )}

      {/* ─── Tab Switcher ──────────────────────────────────────────────── */}
      <div className="flex items-center gap-1.5 p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] w-fit">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                setSearchQuery("");
              }}
              className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold transition-all ${
                isActive
                  ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                  : "text-[var(--muted)] hover:text-[var(--foreground)]"
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${isActive ? "text-indigo-500" : ""}`} />
              <span>{tab.label}</span>
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-bold ${
                  isActive ? "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20" : "bg-[var(--surface-elevated)] text-[var(--muted)]"
                }`}
              >
                {tab.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* ── TAB 1: ERROR TELEMETRY ─────────────────────────────────────── */}
      {activeTab === "telemetry" && (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] shadow-xs overflow-hidden space-y-4">
          {/* Controls Bar */}
          <div className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-[var(--border)]">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20">
                <ShieldAlert className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-[var(--foreground)]">System Error Telemetry</h2>
                <p className="text-[11px] text-[var(--muted)]">API failures, SMTP errors, OAuth failures, and runtime crashes.</p>
              </div>
            </div>

            <div className="flex items-center gap-2.5 flex-wrap">
              {/* Search input */}
              <div className="relative">
                <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--muted-soft)]" />
                <input
                  type="text"
                  placeholder="Filter logs..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-8 pr-3 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:border-rose-500 outline-none transition-all"
                />
              </div>

              {/* Severity Category Filter */}
              <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs">
                <Filter className="w-3 h-3 text-[var(--muted)]" />
                <select
                  value={selectedErrorFilter}
                  onChange={(e) => setSelectedErrorFilter(e.target.value)}
                  className="bg-transparent text-[var(--foreground)] font-medium outline-none cursor-pointer text-xs"
                >
                  <option value="all">All ({errorLogs.length})</option>
                  <option value="ai">AI & Quota</option>
                  <option value="smtp">SMTP Delivery</option>
                  <option value="auth">OAuth / Auth</option>
                  <option value="crash">Critical Crashes</option>
                </select>
              </div>

              {errorLogs.length > 0 && (
                <button
                  onClick={() => setClearDialog(true)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 text-rose-600 dark:text-rose-400 border border-rose-500/20 text-xs font-semibold transition-all"
                >
                  <Trash2 className="w-3 h-3" />
                  <span>Clear All</span>
                </button>
              )}
            </div>
          </div>

          {loading ? (
            <div className="p-6 space-y-3">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-12 rounded-xl bg-[var(--surface-input)] animate-pulse" />
              ))}
            </div>
          ) : filteredErrorLogs.length === 0 ? (
            <div className="p-12 text-center text-xs text-[var(--muted)] space-y-1.5">
              <CheckCircle2 className="w-6 h-6 text-emerald-500 mx-auto mb-2" />
              <p className="font-bold text-[var(--foreground)]">No Errors Recorded</p>
              <p className="text-[11px] text-[var(--muted)]">All monitored subsystems are running cleanly.</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                  <tr>
                    <th className="py-3 px-4">Timestamp</th>
                    <th className="py-3 px-4">Severity</th>
                    <th className="py-3 px-4">Source</th>
                    <th className="py-3 px-4">User</th>
                    <th className="py-3 px-4">Message</th>
                    <th className="py-3 px-4 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {filteredErrorLogs.map((log) => {
                    const isCritical = log.severity === "critical";
                    const isWarning = log.severity === "warning";

                    return (
                      <tr key={log.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                        <td className="py-3 px-4 text-[var(--muted-soft)] font-mono whitespace-nowrap">
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold border uppercase font-mono ${
                              isCritical
                                ? "bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20"
                                : isWarning
                                ? "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20"
                                : "bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/20"
                            }`}
                          >
                            {log.severity}
                          </span>
                        </td>
                        <td className="py-3 px-4 font-mono font-medium text-[var(--foreground)] whitespace-nowrap">
                          {log.source}
                        </td>
                        <td className="py-3 px-4 text-[var(--muted)] whitespace-nowrap">
                          {log.user_email || "System"}
                        </td>
                        <td className="py-3 px-4 text-[var(--foreground)] max-w-md truncate font-mono text-[11px]">
                          {log.message}
                        </td>
                        <td className="py-3 px-4 text-right space-x-1 whitespace-nowrap">
                          <button
                            onClick={() => setSelectedError(log)}
                            className="p-1.5 rounded-lg hover:bg-[var(--surface-input)] text-[var(--muted)] hover:text-indigo-500 transition-all"
                            title="Inspect Details"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => handleDeleteErrorLog(log.id)}
                            className="p-1.5 rounded-lg hover:bg-rose-500/10 text-[var(--muted)] hover:text-rose-500 transition-all"
                            title="Clear Record"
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

      {/* ── TAB 2: AUDIT TRAIL ─────────────────────────────────────────── */}
      {activeTab === "audit" && (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] shadow-xs overflow-hidden space-y-4">
          <div className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-[var(--border)]">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20">
                <Activity className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-[var(--foreground)]">Administrative Audit Log</h2>
                <p className="text-[11px] text-[var(--muted)]">Logged events for all superuser mutations, role changes, and security actions.</p>
              </div>
            </div>

            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--muted-soft)]" />
              <input
                type="text"
                placeholder="Search audit trail..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-8 pr-3 py-1.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:border-indigo-500 outline-none transition-all"
              />
            </div>
          </div>

          {loading ? (
            <div className="p-6 space-y-3">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-12 rounded-xl bg-[var(--surface-input)] animate-pulse" />
              ))}
            </div>
          ) : filteredAuditLogs.length === 0 ? (
            <div className="p-12 text-center text-xs text-[var(--muted)]">
              No audit logs recorded yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                  <tr>
                    <th className="py-3 px-4">Timestamp</th>
                    <th className="py-3 px-4">Admin User</th>
                    <th className="py-3 px-4">Action</th>
                    <th className="py-3 px-4">Target</th>
                    <th className="py-3 px-4">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {filteredAuditLogs.map((log) => (
                    <tr key={log.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                      <td className="py-3 px-4 text-[var(--muted-soft)] font-mono whitespace-nowrap">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="py-3 px-4 font-medium text-[var(--foreground)] whitespace-nowrap font-mono">
                        {log.admin_email}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
                          {log.action}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-[var(--muted)] font-mono text-[11px] whitespace-nowrap">
                        {log.target_type ? `${log.target_type}: ${log.target_id || ""}` : "—"}
                      </td>
                      <td className="py-3 px-4 text-[var(--foreground)] text-[11px] max-w-lg truncate">
                        {log.details || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ── TAB 3: IP DEFENSE ─────────────────────────────────────────── */}
      {activeTab === "ip" && (
        <div className="space-y-6">
          {/* IP Ban Form */}
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] p-5 md:p-6 shadow-xs space-y-4">
            <div className="flex items-center gap-2.5 pb-4 border-b border-[var(--border)]">
              <div className="p-2 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20">
                <ShieldAlert className="w-4 h-4" />
              </div>
              <div>
                <h2 className="text-sm md:text-base font-bold text-[var(--foreground)]">Block Malicious IP Address</h2>
                <p className="text-[11px] text-[var(--muted)]">FastAPI IP Guard middleware will reject all incoming connections from this address with HTTP 403.</p>
              </div>
            </div>

            <form onSubmit={handleBanIp} className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Target IP Address</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 192.168.1.100"
                  value={newIp}
                  onChange={(e) => setNewIp(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] font-mono focus:border-rose-500 outline-none transition-all"
                />
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Reason</label>
                <input
                  type="text"
                  placeholder="e.g. Rate limit abuse"
                  value={banReason}
                  onChange={(e) => setBanReason(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:border-rose-500 outline-none transition-all"
                />
              </div>

              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={banning}
                  className="w-full py-2.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-all flex items-center justify-center gap-2"
                >
                  <Lock className="w-3.5 h-3.5" />
                  <span>{banning ? "Blocking..." : "Execute IP Block"}</span>
                </button>
              </div>
            </form>
          </div>

          {/* Blocked IPs Table */}
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface-elevated)] shadow-xs overflow-hidden">
            <div className="p-4 border-b border-[var(--border)]">
              <h2 className="text-sm font-bold text-[var(--foreground)]">Blocked IP Addresses</h2>
              <p className="text-[11px] text-[var(--muted)]">{bannedIps.length} {bannedIps.length === 1 ? "address" : "addresses"} currently blacklisted.</p>
            </div>

            {loading ? (
              <div className="p-6 space-y-3">
                <div className="h-12 rounded-xl bg-[var(--surface-input)] animate-pulse" />
              </div>
            ) : bannedIps.length === 0 ? (
              <div className="p-12 text-center text-xs text-[var(--muted)] space-y-1.5">
                <ShieldCheck className="w-6 h-6 text-emerald-500 mx-auto mb-2" />
                <p className="font-bold text-[var(--foreground)]">No Blocked IP Addresses</p>
                <p className="text-[11px] text-[var(--muted)]">All standard public traffic is permitted.</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                    <tr>
                      <th className="py-3 px-4">Blocked IP</th>
                      <th className="py-3 px-4">Reason</th>
                      <th className="py-3 px-4">Blocked At</th>
                      <th className="py-3 px-4 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {bannedIps.map((b) => (
                      <tr key={b.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                        <td className="py-3 px-4 font-mono font-bold text-rose-600 dark:text-rose-400">
                          {b.ip_address}
                        </td>
                        <td className="py-3 px-4 text-[var(--foreground)]">{b.reason || "No reason specified"}</td>
                        <td className="py-3 px-4 text-[var(--muted-soft)] font-mono text-[11px]">
                          {new Date(b.created_at).toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <button
                            onClick={() => handleUnbanIp(b.ip_address)}
                            className="px-3 py-1 rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 text-xs font-semibold transition-all"
                          >
                            Unblock
                          </button>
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

      {/* ─── Inspect Error Detail Modal ───────────────────────────────── */}
      {selectedError && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-in">
          <div className="w-full max-w-xl rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xl p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-rose-500" />
                <h3 className="font-bold text-sm text-[var(--foreground)]">
                  System Error Telemetry Record
                </h3>
              </div>
              <button
                onClick={() => setSelectedError(null)}
                className="p-1 rounded-lg text-[var(--muted)] hover:text-[var(--foreground)]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Severity:</span>
                <span className="font-mono font-bold uppercase text-rose-600 dark:text-rose-400">{selectedError.severity}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Source Endpoint / Module:</span>
                <span className="font-mono font-bold text-[var(--foreground)]">{selectedError.source}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Error Type:</span>
                <span className="font-mono text-[var(--foreground)]">{selectedError.error_type}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Timestamp:</span>
                <span className="font-mono text-[var(--muted-soft)]">{new Date(selectedError.created_at).toLocaleString()}</span>
              </div>

              <div className="pt-2 space-y-1">
                <span className="text-[var(--muted)] font-semibold block">Full Error Payload & Stack Trace:</span>
                <pre className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[11px] font-mono text-rose-600 dark:text-rose-400 overflow-x-auto max-h-56 whitespace-pre-wrap">
                  {selectedError.message}
                </pre>
              </div>
            </div>

            <div className="pt-3 border-t border-[var(--border)] flex justify-end">
              <button
                onClick={() => setSelectedError(null)}
                className="px-4 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs font-semibold text-[var(--foreground)] hover:bg-[var(--border)] transition-all"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ─── Clear All Confirm Dialog ─────────────────────────────────── */}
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

      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
}
