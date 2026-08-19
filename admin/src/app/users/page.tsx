"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { api, AdminUser } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import {
  Users,
  Search,
  CheckCircle2,
  Trash2,
  Cpu,
  RefreshCw,
  UserCheck,
  UserX,
  UserIcon,
  Shield,
  Crown,
  Terminal,
  ChevronLeft,
  ChevronRight,
  TrendingUp,
  Clock,
  Sparkles,
  Download,
} from "lucide-react";

type FilterType = "all" | "active" | "banned" | "verified" | "google" | "premium";
type MainTab = "users" | "guests";

interface GuestSessionItem {
  id: string;
  ai_replies_used: number;
  is_converted: boolean;
  converted_user_id: string | null;
  converted_at: string | null;
  created_at: string;
  last_seen_at: string;
}

const PAGE_SIZE = 50;

export default function UserManagementPage() {
  const [activeTab, setActiveTab] = useState<MainTab>("users");

  // Registered Users State
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [searchTerm, setSearchTerm] = useState("");
  const [filterType, setFilterType] = useState<FilterType>("all");

  // Guest Sessions State
  const [guestSessions, setGuestSessions] = useState<GuestSessionItem[]>([]);
  const [totalGuestSessions, setTotalGuestSessions] = useState(0);
  const [guestLoading, setGuestLoading] = useState(false);
  const [guestPage, setGuestPage] = useState(0);

  const [actionLoading, setActionLoading] = useState(false);
  const [toastMessage, setToastMessage] = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const searchDebounce = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [dialog, setDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
    confirmText: string;
    variant: "danger" | "warning" | "info";
    onConfirm: () => void;
  }>({
    isOpen: false,
    title: "",
    description: "",
    confirmText: "",
    variant: "danger",
    onConfirm: () => {},
  });

  const fetchUsers = useCallback(async (pg: number, search: string, filter: FilterType) => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(pg * PAGE_SIZE),
      });
      if (search.trim()) params.append("search", search.trim());
      if (filter !== "all") params.append("filter", filter);

      const res = await api.get(`/admin/users?${params.toString()}`);
      const data: AdminUser[] = res.data;
      setUsers(data);
      const headerTotal = res.headers?.["x-total-count"];
      setTotal(headerTotal ? parseInt(headerTotal) : pg * PAGE_SIZE + data.length);
    } catch (err) {
      console.error("Failed to fetch users", err);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchGuestSessions = useCallback(async (pg: number) => {
    setGuestLoading(true);
    try {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(pg * PAGE_SIZE),
      });
      const res = await api.get(`/admin/guest-sessions?${params.toString()}`);
      setGuestSessions(res.data.sessions || []);
      setTotalGuestSessions(res.data.total_guest_sessions || 0);
    } catch (err) {
      console.error("Failed to fetch guest sessions", err);
    } finally {
      setGuestLoading(false);
    }
  }, []);

  useEffect(() => {
    if (activeTab === "users") {
      fetchUsers(page, searchTerm, filterType);
    } else {
      fetchGuestSessions(guestPage);
    }
  }, [page, filterType, activeTab, guestPage]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleSearchChange = (value: string) => {
    setSearchTerm(value);
    if (searchDebounce.current) clearTimeout(searchDebounce.current);
    searchDebounce.current = setTimeout(() => {
      setPage(0);
      fetchUsers(0, value, filterType);
    }, 400);
  };

  const handleFilterChange = (f: FilterType) => {
    setFilterType(f);
    setPage(0);
  };

  const openPremiumDialog = (user: AdminUser) => {
    const newPremium = !user.is_premium;
    setDialog({
      isOpen: true,
      title: newPremium ? "Grant VIP Premium Status" : "Revoke VIP Premium Status",
      description: newPremium
        ? `Are you sure you want to GRANT VIP Premium access to user '${user.email}'? They will bypass all ads and daily free message limits.`
        : `Are you sure you want to REVOKE VIP Premium access from user '${user.email}'?`,
      confirmText: newPremium ? "Grant VIP" : "Revoke VIP",
      variant: newPremium ? "info" : "warning",
      onConfirm: () => executeTogglePremium(user),
    });
  };

  const executeTogglePremium = async (user: AdminUser) => {
    const newPremium = !user.is_premium;
    setActionLoading(true);
    try {
      await api.put(`/admin/users/${user.id}/premium`, { is_premium: newPremium });
      setUsers((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_premium: newPremium } : u)));
      setToastMessage({ msg: `User '${user.email}' VIP status set to ${newPremium ? "VIP Member" : "Free User"}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to update VIP status.", type: "error" });
    } finally {
      setActionLoading(false);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const openSuperuserDialog = (user: AdminUser) => {
    const newSuperuser = !user.is_superuser;
    setDialog({
      isOpen: true,
      title: newSuperuser ? "Promote User to Superuser Admin" : "Revoke Superuser Admin Status",
      description: newSuperuser
        ? `Are you sure you want to PROMOTE '${user.email}' to Superuser Admin? They will have full read/write administrative access.`
        : `Are you sure you want to REVOKE Superuser Admin status from '${user.email}'?`,
      confirmText: newSuperuser ? "Promote to Admin" : "Revoke Admin",
      variant: newSuperuser ? "info" : "warning",
      onConfirm: () => executeToggleSuperuser(user),
    });
  };

  const executeToggleSuperuser = async (user: AdminUser) => {
    const newSuperuser = !user.is_superuser;
    setActionLoading(true);
    try {
      await api.put(`/admin/users/${user.id}/superuser`, { is_superuser: newSuperuser });
      setUsers((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_superuser: newSuperuser } : u)));
      setToastMessage({ msg: `User '${user.email}' superuser status updated.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to update superuser status.", type: "error" });
    } finally {
      setActionLoading(false);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const openStatusDialog = (user: AdminUser) => {
    const newStatus = !user.is_active;
    setDialog({
      isOpen: true,
      title: newStatus ? "Unban Account" : "Ban Account",
      description: newStatus
        ? `Are you sure you want to restore access for user '${user.email}'?`
        : `Are you sure you want to BAN user '${user.email}'? They will no longer be able to log in.`,
      confirmText: newStatus ? "Unban User" : "Ban User",
      variant: newStatus ? "info" : "warning",
      onConfirm: () => executeToggleStatus(user),
    });
  };

  const executeToggleStatus = async (user: AdminUser) => {
    const newStatus = !user.is_active;
    setActionLoading(true);
    try {
      await api.put(`/admin/users/${user.id}/status`, { is_active: newStatus });
      setUsers((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_active: newStatus } : u)));
      setToastMessage({ msg: `User '${user.email}' status updated to ${newStatus ? "Active" : "Banned"}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to update user status.", type: "error" });
    } finally {
      setActionLoading(false);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const openDeleteDialog = (user: AdminUser) => {
    setDialog({
      isOpen: true,
      title: "Permanently Delete User",
      description: `DANGER: Are you sure you want to PERMANENTLY DELETE user '${user.email}'? This action is irreversible and purges all chat history and personal data.`,
      confirmText: "Permanently Delete",
      variant: "danger",
      onConfirm: () => executeDeleteUser(user),
    });
  };

  const executeDeleteUser = async (user: AdminUser) => {
    setActionLoading(true);
    try {
      await api.delete(`/admin/users/${user.id}`);
      setUsers((prev) => prev.filter((u) => u.id !== user.id));
      setToastMessage({ msg: `User '${user.email}' permanently deleted.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to delete user.", type: "error" });
    } finally {
      setActionLoading(false);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const totalPages = Math.ceil(total / PAGE_SIZE);
  const totalGuestPages = Math.ceil(totalGuestSessions / PAGE_SIZE);

  const exportUsersCSV = () => {
    if (!users || users.length === 0) return;
    const headers = ["ID", "Email", "Full Name", "Is Premium", "Is Superuser", "Is Active", "OAuth Provider", "Tokens Used"];
    const rows = users.map((u) => [
      `"${u.id}"`,
      `"${u.email}"`,
      `"${u.full_name || ""}"`,
      u.is_premium ? "VIP" : "Standard",
      u.is_superuser ? "Admin" : "User",
      u.is_active ? "Active" : "Banned",
      u.has_google_account ? "Google" : "Email",
      u.total_tokens_used,
    ]);
    const csvContent = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `user_accounts_export_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="space-y-8 w-full">
      {/* Title Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-6">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider mb-1">
            <Terminal className="w-4 h-4 text-cyan-500" />
            <span>Identity &amp; Access Management (IAM)</span>
          </div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center gap-3">
            <Users className="w-8 h-8 text-cyan-400" />
            User &amp; Guest Sessions Vault
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Monitor registered user accounts, Superuser Admin elevation, Google OAuth accounts, VIP memberships, and anonymous guest trial sessions.
          </p>
        </div>

        {/* Header Action Buttons */}
        <div className="flex items-center gap-2 self-start">
          <button
            onClick={exportUsersCSV}
            disabled={users.length === 0}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#13141F] border border-white/[0.08] hover:border-emerald-400/40 text-emerald-400 text-xs font-mono font-bold transition-all shadow-md disabled:opacity-40"
          >
            <Download className="w-3.5 h-3.5" />
            Export CSV
          </button>
          <button
            onClick={() => (activeTab === "users" ? fetchUsers(page, searchTerm, filterType) : fetchGuestSessions(guestPage))}
            disabled={loading || guestLoading}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 text-zinc-200 text-xs font-mono font-bold transition-all shadow-md"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading || guestLoading ? "animate-spin" : ""}`} />
            Refresh Directory
          </button>
        </div>
      </div>

      {/* Main Tab Selector Bar */}
      <div className="flex items-center gap-2 border-b border-zinc-800 pb-3">
        <button
          onClick={() => setActiveTab("users")}
          className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-mono font-bold transition-all ${
            activeTab === "users"
              ? "bg-gradient-to-r from-amber-400 to-yellow-500 text-black font-bold shadow-md shadow-amber-500/20"
              : "bg-zinc-900 text-zinc-400 border border-zinc-800 hover:text-white"
          }`}
        >
          <Users className="w-4 h-4" />
          Registered Users ({total})
        </button>

        <button
          onClick={() => setActiveTab("guests")}
          className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-mono font-bold transition-all ${
            activeTab === "guests"
              ? "bg-gradient-to-r from-cyan-400 to-blue-500 text-black font-bold shadow-md shadow-cyan-500/20"
              : "bg-zinc-900 text-zinc-400 border border-zinc-800 hover:text-white"
          }`}
        >
          <Sparkles className="w-4 h-4" />
          Guest Trial Sessions ({totalGuestSessions})
        </button>
      </div>

      {/* ── TAB 1: REGISTERED USERS ─────────────────────────────────────── */}
      {activeTab === "users" && (
        <div className="space-y-6">
          {/* Filter & Search Bar */}
          <div className="p-4 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 flex flex-col md:flex-row items-center justify-between gap-4 shadow-xl font-mono">
            <div className="relative w-full md:w-80">
              <Search className="w-4 h-4 text-zinc-500 absolute left-3.5 top-3.5" />
              <input
                type="text"
                placeholder="Search email or identity..."
                value={searchTerm}
                onChange={(e) => handleSearchChange(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs focus:border-cyan-500 outline-none"
              />
            </div>

            <div className="flex items-center gap-2 overflow-x-auto w-full md:w-auto">
              {(["all", "premium", "active", "banned", "verified", "google"] as FilterType[]).map((f) => {
                const labels: Record<FilterType, string> = {
                  all: "All", premium: "VIP", active: "Active",
                  banned: "Banned", verified: "Verified", google: "Google",
                };
                const active = filterType === f;
                const colors: Record<FilterType, string> = {
                  all: "cyan", premium: "amber", active: "emerald",
                  banned: "rose", verified: "violet", google: "blue",
                };
                const c = colors[f];
                return (
                  <button
                    key={f}
                    onClick={() => handleFilterChange(f)}
                    className={`px-3.5 py-2 rounded-xl text-xs font-bold transition-all ${
                      active
                        ? `bg-${c}-600 text-white shadow-md border border-${c}-400/30`
                        : `bg-zinc-900 text-zinc-400 border border-zinc-800 hover:text-white`
                    }`}
                  >
                    {labels[f]}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Users Table */}
          {loading ? (
            <div className="text-zinc-500 py-12 text-center font-mono text-xs">Loading user records...</div>
          ) : users.length === 0 ? (
            <div className="p-12 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 text-center text-zinc-400 shadow-xl font-mono">
              <Users className="w-12 h-12 text-zinc-500 mx-auto mb-3" />
              <p className="font-bold text-white">No User Records Match Criteria</p>
              <p className="text-xs text-zinc-500 mt-1">Adjust search parameters or filter tabs.</p>
            </div>
          ) : (
            <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 shadow-xl overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-zinc-950 font-bold uppercase text-zinc-400 border-b border-zinc-800">
                    <tr>
                      <th className="px-4 py-3">User Profile</th>
                      <th className="px-4 py-3">VIP Membership</th>
                      <th className="px-4 py-3">IAM Superuser Role</th>
                      <th className="px-4 py-3">Account State</th>
                      <th className="px-4 py-3">OAuth Provider</th>
                      <th className="px-4 py-3">Token Consumption</th>
                      <th className="px-4 py-3 text-right">Privilege Controls</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/80">
                    {users.map((u) => (
                      <tr key={u.id} className="hover:bg-zinc-900/60 transition-colors">
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-3">
                            <div className="w-9 h-9 rounded-full bg-gradient-to-tr from-cyan-600 to-indigo-600 text-white font-bold flex items-center justify-center text-xs shadow-md border border-cyan-400/30">
                              {u.email.substring(0, 1).toUpperCase()}
                            </div>
                            <div>
                              <span className="font-bold text-white block">{u.email}</span>
                              <span className="text-[11px] text-zinc-400">{u.full_name || "Standard Account"}</span>
                            </div>
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          {u.is_premium ? (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold bg-amber-500/20 text-amber-400 border border-amber-500/40">
                              <Crown className="w-3.5 h-3.5 text-amber-400" /> VIP Premium
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-medium bg-zinc-900 text-zinc-400 border border-zinc-800">
                              Standard Plan
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {u.is_superuser ? (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold bg-cyan-500/20 text-cyan-400 border border-cyan-500/40">
                              <Shield className="w-3.5 h-3.5 text-cyan-400" /> Superuser Admin
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-medium bg-zinc-900 text-zinc-400 border border-zinc-800">
                              <UserIcon className="w-3.5 h-3.5 text-zinc-500" /> Regular User
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {u.is_active ? (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/40">
                              <UserCheck className="w-3.5 h-3.5 text-emerald-400" /> Active
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold bg-rose-500/20 text-rose-400 border border-rose-500/40">
                              <UserX className="w-3.5 h-3.5 text-rose-400" /> Banned
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {u.has_google_account ? (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-semibold bg-blue-500/20 text-blue-400 border border-blue-500/30">
                              Google OAuth
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-semibold bg-zinc-900 text-zinc-400 border border-zinc-800">
                              Email / Pass
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-1.5 text-xs font-bold text-cyan-400">
                            <Cpu className="w-3.5 h-3.5 text-cyan-400" />
                            <span>{u.total_tokens_used.toLocaleString()} tokens</span>
                          </div>
                          <span className="text-[10px] text-zinc-500 block">{u.total_conversations} chats</span>
                        </td>
                        <td className="px-4 py-3 text-right space-x-2">
                          <button
                            onClick={() => openSuperuserDialog(u)}
                            disabled={actionLoading}
                            className={`px-2.5 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                              u.is_superuser
                                ? "bg-cyan-500/20 text-cyan-400 border-cyan-500/40 hover:bg-rose-500/20 hover:text-rose-400"
                                : "bg-zinc-900 hover:bg-cyan-500/20 text-zinc-300 hover:text-cyan-400 border-zinc-800 hover:border-cyan-500/40"
                            }`}
                          >
                            <Shield className="w-3.5 h-3.5 inline mr-1" />
                            {u.is_superuser ? "Admin" : "+ Admin"}
                          </button>

                          <button
                            onClick={() => openPremiumDialog(u)}
                            disabled={actionLoading}
                            className={`px-2.5 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                              u.is_premium
                                ? "bg-amber-500/20 text-amber-400 border-amber-500/40 hover:bg-rose-500/20 hover:text-rose-400"
                                : "bg-zinc-900 hover:bg-amber-500/20 text-zinc-300 hover:text-amber-400 border-zinc-800 hover:border-amber-500/40"
                            }`}
                          >
                            <Crown className="w-3.5 h-3.5 inline mr-1" />
                            {u.is_premium ? "VIP" : "+ VIP"}
                          </button>

                          <button
                            onClick={() => openStatusDialog(u)}
                            disabled={actionLoading || u.is_superuser}
                            className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition-all ${
                              u.is_active
                                ? "bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border-rose-500/30"
                                : "bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
                            } disabled:opacity-40`}
                          >
                            {u.is_active ? "Ban" : "Unban"}
                          </button>

                          <button
                            onClick={() => openDeleteDialog(u)}
                            disabled={actionLoading || u.is_superuser}
                            className="px-2.5 py-1.5 bg-zinc-900 hover:bg-rose-500/20 text-zinc-400 hover:text-rose-400 rounded-lg text-xs border border-zinc-800 transition-all disabled:opacity-40"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {totalPages > 1 && (
                <div className="flex items-center justify-between mt-4 pt-4 border-t border-zinc-800 font-mono text-xs text-zinc-400">
                  <span>Showing {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, total)} of {total} users</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setPage((p) => Math.max(0, p - 1))}
                      disabled={page === 0 || loading}
                      className="p-1.5 rounded-lg bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 disabled:opacity-40 transition-all"
                    >
                      <ChevronLeft className="w-4 h-4" />
                    </button>
                    <span className="px-3 py-1 rounded-lg bg-zinc-900 border border-zinc-800">Page {page + 1} / {totalPages}</span>
                    <button
                      onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                      disabled={page >= totalPages - 1 || loading}
                      className="p-1.5 rounded-lg bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 disabled:opacity-40 transition-all"
                    >
                      <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* ── TAB 2: GUEST TRIAL SESSIONS ─────────────────────────────────── */}
      {activeTab === "guests" && (
        <div className="space-y-6">

          {/* Guest Sessions Table */}
          {guestLoading ? (
            <div className="text-zinc-500 py-12 text-center font-mono text-xs">Loading guest sessions...</div>
          ) : guestSessions.length === 0 ? (
            <div className="p-12 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 text-center text-zinc-400 shadow-xl font-mono">
              <Sparkles className="w-12 h-12 text-zinc-500 mx-auto mb-3" />
              <p className="font-bold text-white">No Guest Sessions Found</p>
              <p className="text-xs text-zinc-500 mt-1">Anonymous guest trial sessions will appear here as users start trial chats.</p>
            </div>
          ) : (
            <div className="p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 shadow-xl overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-zinc-950 font-bold uppercase text-zinc-400 border-b border-zinc-800">
                    <tr>
                      <th className="px-4 py-3">Session ID</th>
                      <th className="px-4 py-3">Trial AI Replies Used</th>
                      <th className="px-4 py-3">Conversion Status</th>
                      <th className="px-4 py-3">Session Created</th>
                      <th className="px-4 py-3">Last Active</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/80">
                    {guestSessions.map((s) => (
                      <tr key={s.id} className="hover:bg-zinc-900/60 transition-colors">
                        <td className="px-4 py-3">
                          <span className="font-bold text-white font-mono">{s.id.substring(0, 18)}...</span>
                        </td>
                        <td className="px-4 py-3">
                          <span className="px-2.5 py-1 rounded-md text-xs font-bold bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                            {s.ai_replies_used} replies
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          {s.is_converted ? (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/40">
                              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> Converted Account
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[10px] font-medium bg-zinc-900 text-zinc-400 border border-zinc-800">
                              Anonymous Visitor
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-zinc-400 font-mono">
                          {new Date(s.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 text-zinc-400 font-mono">
                          {new Date(s.last_seen_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {totalGuestPages > 1 && (
                <div className="flex items-center justify-between mt-4 pt-4 border-t border-zinc-800 font-mono text-xs text-zinc-400">
                  <span>Showing {guestPage * PAGE_SIZE + 1}–{Math.min((guestPage + 1) * PAGE_SIZE, totalGuestSessions)} of {totalGuestSessions} guest sessions</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setGuestPage((p) => Math.max(0, p - 1))}
                      disabled={guestPage === 0 || guestLoading}
                      className="p-1.5 rounded-lg bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 disabled:opacity-40 transition-all"
                    >
                      <ChevronLeft className="w-4 h-4" />
                    </button>
                    <span className="px-3 py-1 rounded-lg bg-zinc-900 border border-zinc-800">Page {guestPage + 1} / {totalGuestPages}</span>
                    <button
                      onClick={() => setGuestPage((p) => Math.min(totalGuestPages - 1, p + 1))}
                      disabled={guestPage >= totalGuestPages - 1 || guestLoading}
                      className="p-1.5 rounded-lg bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 disabled:opacity-40 transition-all"
                    >
                      <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      <ConfirmDialog
        isOpen={dialog.isOpen}
        title={dialog.title}
        description={dialog.description}
        confirmText={dialog.confirmText}
        variant={dialog.variant}
        loading={actionLoading}
        onConfirm={dialog.onConfirm}
        onClose={() => setDialog((prev) => ({ ...prev, isOpen: false }))}
      />

      <Toast
        message={toastMessage?.msg || null}
        type={toastMessage?.type || "success"}
        onClose={() => setToastMessage(null)}
      />
    </div>
  );
}
