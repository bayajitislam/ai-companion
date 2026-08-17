"use client";

import { useEffect, useState } from "react";
import { api, AuditLog, BannedIP, SystemErrorLog } from "@/lib/api";
import Toast from "@/components/ui/Toast";
import { Skeleton } from "@/components/ui/Skeleton";
import { ShieldCheck, ShieldAlert, ShieldX, RefreshCw, Lock, Terminal, Activity, AlertTriangle, Trash2, Cpu, Mail, Chrome, Filter } from "lucide-react";

export default function SecurityLogsPage() {
  const [activeTab, setActiveTab] = useState<"telemetry" | "audit" | "ip">("telemetry");
  const [errorLogs, setErrorLogs] = useState<SystemErrorLog[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [bannedIps, setBannedIps] = useState<BannedIP[]>([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const [selectedErrorFilter, setSelectedErrorFilter] = useState<string>("all");

  // New IP Ban form state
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
      setToast({ msg: "Error telemetry record cleared.", type: "success" });
    } catch (err) {
      setToast({ msg: "Failed to delete error record.", type: "error" });
    }
  };

  const handleClearAllErrorLogs = async () => {
    if (!confirm("Are you sure you want to clear all error crash logs?")) return;
    try {
      await api.delete("/admin/error-logs");
      setErrorLogs([]);
      setToast({ msg: "All error telemetry records cleared.", type: "success" });
    } catch (err) {
      setToast({ msg: "Failed to clear error records.", type: "error" });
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
      setToast({ msg: `IP Address ${res.data.ip_address} blocked successfully!`, type: "success" });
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
      setToast({ msg: `IP Address ${ipAddress} unblocked successfully.`, type: "success" });
    } catch (err) {
      setToast({ msg: "Failed to unblock IP address.", type: "error" });
    }
  };

  // Filtered Error Telemetry
  const filteredErrorLogs = errorLogs.filter((err) => {
    if (selectedErrorFilter === "all") return true;
    if (selectedErrorFilter === "ai") return err.error_type.includes("ai_") || err.source.includes("AI");
    if (selectedErrorFilter === "smtp") return err.error_type.includes("smtp") || err.source.includes("SMTP");
    if (selectedErrorFilter === "auth") return err.error_type.includes("oauth") || err.source.includes("OAuth");
    if (selectedErrorFilter === "crash") return err.severity === "critical" || err.error_type === "system_crash";
    return true;
  });

  return (
    <div className="space-y-8 w-full font-mono">
      {/* Title Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-6">
        <div>
          <div className="flex items-center gap-2 text-xs text-cyan-400 font-bold uppercase tracking-wider mb-1">
            <Terminal className="w-4 h-4 text-cyan-500" />
            <span>Telemetry Crash Intelligence & System Audit</span>
          </div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center gap-3 font-sans">
            <ShieldCheck className="w-8 h-8 text-cyan-400" />
            Security & System Error Telemetry Console
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Real-time backend error crash logs, AI quota/balance alerts, SMTP delivery failures, and IP intrusion defense.
          </p>
        </div>
        <button
          onClick={fetchData}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 text-zinc-200 text-xs font-bold transition-all shadow-md self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Fetch Telemetry Stream
        </button>
      </div>

      {/* Tabs Switcher */}
      <div className="p-2 rounded-xl bg-[#0E0E12]/90 border border-zinc-800 flex flex-wrap items-center gap-2 shadow-xl text-xs">
        <button
          onClick={() => setActiveTab("telemetry")}
          className={`px-5 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
            activeTab === "telemetry"
              ? "bg-rose-600 text-white shadow-md shadow-rose-600/20 border border-rose-400/30"
              : "text-zinc-400 hover:text-white"
          }`}
        >
          <AlertTriangle className="w-4 h-4" />
          [SYSTEM CRASH & ERROR LOGS] ({errorLogs.length})
        </button>

        <button
          onClick={() => setActiveTab("audit")}
          className={`px-5 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
            activeTab === "audit"
              ? "bg-cyan-600 text-white shadow-md shadow-cyan-600/20 border border-cyan-400/30"
              : "text-zinc-400 hover:text-white"
          }`}
        >
          <Terminal className="w-4 h-4" />
          [AUDIT TRAIL] ({auditLogs.length})
        </button>

        <button
          onClick={() => setActiveTab("ip")}
          className={`px-5 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${
            activeTab === "ip"
              ? "bg-purple-600 text-white shadow-md shadow-purple-600/20 border border-purple-400/30"
              : "text-zinc-400 hover:text-purple-400"
          }`}
        >
          <ShieldX className="w-4 h-4" />
          [IP INTRUSION DEFENSE] ({bannedIps.length})
        </button>
      </div>

      {/* TAB 1: SYSTEM CRASH & ERROR TELEMETRY LOGS */}
      {activeTab === "telemetry" && (
        <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 space-y-6 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20">
                <ShieldAlert className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white">System Error Telemetry & Crash Stream</h2>
                <p className="text-xs text-zinc-400">Captures Gemini API balance/quota failures, SMTP errors, Google OAuth failures, and runtime crash logs.</p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              {/* Filter Selector */}
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-900 border border-zinc-800 text-xs">
                <Filter className="w-3.5 h-3.5 text-zinc-400" />
                <select
                  value={selectedErrorFilter}
                  onChange={(e) => setSelectedErrorFilter(e.target.value)}
                  className="bg-transparent text-cyan-300 font-bold outline-none cursor-pointer"
                >
                  <option value="all" className="bg-zinc-900">All Error Telemetry ({errorLogs.length})</option>
                  <option value="ai" className="bg-zinc-900">AI API & Quota Errors</option>
                  <option value="smtp" className="bg-zinc-900">SMTP Email Delivery</option>
                  <option value="auth" className="bg-zinc-900">Google OAuth / Auth</option>
                  <option value="crash" className="bg-zinc-900">Critical Crash Logs</option>
                </select>
              </div>

              {errorLogs.length > 0 && (
                <button
                  onClick={handleClearAllErrorLogs}
                  className="px-3 py-1.5 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 text-xs font-bold transition-all flex items-center gap-1.5"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Clear All Logs
                </button>
              )}
            </div>
          </div>

          {loading ? (
            <div className="space-y-3 py-4">
              <Skeleton className="h-12 w-full bg-zinc-800" />
              <Skeleton className="h-12 w-full bg-zinc-800" />
            </div>
          ) : filteredErrorLogs.length === 0 ? (
            <div className="p-8 text-center text-xs text-zinc-500 border border-zinc-800 rounded-xl">
              Zero system errors or crash logs recorded for filter '{selectedErrorFilter}'. All systems operating cleanly!
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-zinc-950 font-bold uppercase text-zinc-400 border-b border-zinc-800">
                  <tr>
                    <th className="px-4 py-3">Timestamp</th>
                    <th className="px-4 py-3">Severity</th>
                    <th className="px-4 py-3">Error Source</th>
                    <th className="px-4 py-3">User Context</th>
                    <th className="px-4 py-3">Detailed Message & Traceback</th>
                    <th className="px-4 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/80">
                  {filteredErrorLogs.map((log) => {
                    const isCritical = log.severity === "critical";
                    return (
                      <tr key={log.id} className="hover:bg-zinc-900/60 transition-colors">
                        <td className="px-4 py-3 text-zinc-400 text-[11px] whitespace-nowrap">
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`px-2.5 py-1 rounded-md text-[10px] font-bold uppercase border ${
                              isCritical
                                ? "bg-rose-500/20 text-rose-400 border-rose-500/40 animate-pulse"
                                : "bg-amber-500/20 text-amber-400 border-amber-500/40"
                            }`}
                          >
                            [{log.severity}]
                          </span>
                        </td>
                        <td className="px-4 py-3 font-bold text-white whitespace-nowrap">
                          {log.source}
                        </td>
                        <td className="px-4 py-3 text-cyan-400 text-[11px] whitespace-nowrap">
                          {log.user_email || "System / Guest"}
                        </td>
                        <td className="px-4 py-3 text-zinc-300 text-[11px] max-w-md break-words">
                          {log.message}
                        </td>
                        <td className="px-4 py-3 text-right whitespace-nowrap">
                          <button
                            onClick={() => handleDeleteErrorLog(log.id)}
                            className="p-1.5 rounded-lg bg-zinc-900 hover:bg-rose-500/20 text-zinc-400 hover:text-rose-400 border border-zinc-800 transition-all"
                            title="Resolve & Dismiss Error"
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

      {/* TAB 2: SYSTEM AUDIT LOGS TABLE */}
      {activeTab === "audit" && (
        <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 space-y-4 shadow-xl">
          <div className="flex items-center justify-between border-b border-zinc-800/80 pb-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                <Activity className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white font-sans">Administrative Audit Log Stream</h2>
                <p className="text-xs text-zinc-400">Cryptographically logged events for all config mutations, user privilege changes, and security actions.</p>
              </div>
            </div>
          </div>

          {loading ? (
            <div className="space-y-3 py-4">
              <Skeleton className="h-10 w-full bg-zinc-800" />
              <Skeleton className="h-10 w-full bg-zinc-800" />
            </div>
          ) : auditLogs.length === 0 ? (
            <div className="p-8 text-center text-xs text-zinc-500 border border-zinc-800 rounded-xl">
              No security audit logs recorded yet. Administrative operations will automatically stream here.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-zinc-950 font-bold uppercase text-zinc-400 border-b border-zinc-800">
                  <tr>
                    <th className="px-4 py-3">Timestamp</th>
                    <th className="px-4 py-3">Admin Account</th>
                    <th className="px-4 py-3">Action</th>
                    <th className="px-4 py-3">Target</th>
                    <th className="px-4 py-3">Operation Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/80">
                  {auditLogs.map((log) => (
                    <tr key={log.id} className="hover:bg-zinc-900/60 transition-colors">
                      <td className="px-4 py-3 text-zinc-400 text-[11px] whitespace-nowrap">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 font-semibold text-white">
                        {log.admin_email}
                      </td>
                      <td className="px-4 py-3">
                        <span className="px-2.5 py-1 rounded-md text-[10px] font-bold bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
                          {log.action}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-zinc-300 text-[11px]">
                        {log.target_type ? `${log.target_type}: ${log.target_id || ""}` : "—"}
                      </td>
                      <td className="px-4 py-3 text-zinc-300 text-[11px]">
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

      {/* TAB 3: IP DEFENSE & BLOCKED LIST */}
      {activeTab === "ip" && (
        <div className="space-y-6">
          {/* Manual IP Ban Form */}
          <div className="p-6 rounded-2xl border border-rose-500/30 bg-[#0E0E12]/90 space-y-4 shadow-xl">
            <div className="flex items-center gap-3 border-b border-rose-500/20 pb-4">
              <div className="p-2.5 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20">
                <ShieldAlert className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-white font-sans">Block Malicious IP Address</h2>
                <p className="text-xs text-zinc-400">FastAPI Middleware will reject all requests from this IP with HTTP 403 Forbidden instantly.</p>
              </div>
            </div>

            <form onSubmit={handleBanIp} className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5">Target IP Address</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 192.168.1.100"
                  value={newIp}
                  onChange={(e) => setNewIp(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-bold focus:border-rose-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1.5">Intrusion Reason</label>
                <input
                  type="text"
                  placeholder="e.g. Rate limit abuse / Brute-force attack"
                  value={banReason}
                  onChange={(e) => setBanReason(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs focus:border-rose-500 outline-none"
                />
              </div>

              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={banning}
                  className="w-full flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-bold text-xs shadow-lg shadow-rose-600/20 border border-rose-400/30 transition-all"
                >
                  <Lock className="w-4 h-4" />
                  {banning ? "Committing Block..." : "Execute IP Block"}
                </button>
              </div>
            </form>
          </div>

          {/* Blocked IP Table */}
          <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 space-y-4 shadow-xl">
            <h3 className="font-extrabold text-white text-base">Currently Blocked IP Addresses</h3>

            {loading ? (
              <Skeleton className="h-20 w-full bg-zinc-800" />
            ) : bannedIps.length === 0 ? (
              <div className="p-8 text-center text-xs text-zinc-500 border border-zinc-800 rounded-xl">
                No IP addresses are currently blocked. Your backend is accepting standard traffic.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-zinc-950 font-bold uppercase text-zinc-400 border-b border-zinc-800">
                    <tr>
                      <th className="px-4 py-3">Blocked IP</th>
                      <th className="px-4 py-3">Reason</th>
                      <th className="px-4 py-3">Blocked At</th>
                      <th className="px-4 py-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/80">
                    {bannedIps.map((b) => (
                      <tr key={b.id} className="hover:bg-zinc-900/60 transition-colors">
                        <td className="px-4 py-3 font-bold text-rose-400">
                          {b.ip_address}
                        </td>
                        <td className="px-4 py-3 text-zinc-300">
                          {b.reason || "No reason specified"}
                        </td>
                        <td className="px-4 py-3 text-zinc-400 text-[11px]">
                          {new Date(b.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            onClick={() => handleUnbanIp(b.ip_address)}
                            className="px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-emerald-500/20 text-zinc-300 hover:text-emerald-400 text-xs font-bold transition-all border border-zinc-800 hover:border-emerald-500/30"
                          >
                            Unblock IP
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

      {/* Toast Notification */}
      <Toast
        message={toast?.msg || null}
        type={toast?.type || "success"}
        onClose={() => setToast(null)}
      />
    </div>
  );
}
