"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { api, AdminUser, DeletedUserRecord } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { LoadingState } from "@/components/ui/LoadingState";
import {
  Users, Search, CheckCircle2, Trash2, Cpu, RefreshCw,
  UserCheck, UserX, UserIcon, Shield, Crown, ChevronLeft,
  ChevronRight, Sparkles, Download, Archive, Bell,
} from "lucide-react";

type FilterType = "all" | "active" | "banned" | "verified" | "google" | "premium";
type MainTab    = "users" | "guests" | "deleted";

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

const FILTERS: { id: FilterType; label: string }[] = [
  { id: "all",      label: "All"      },
  { id: "premium",  label: "VIP"      },
  { id: "active",   label: "Active"   },
  { id: "banned",   label: "Banned"   },
  { id: "verified", label: "Verified" },
  { id: "google",   label: "Google"   },
];

export default function UserManagementPage() {
  const [activeTab, setActiveTab] = useState<MainTab>("users");

  // Registered Users State
  const [users,      setUsers]      = useState<AdminUser[]>([]);
  const [total,      setTotal]      = useState(0);
  const [loading,    setLoading]    = useState(true);
  const [page,       setPage]       = useState(0);
  const [searchTerm, setSearchTerm] = useState("");
  const [filterType, setFilterType] = useState<FilterType>("all");

  // Guest Sessions State
  const [guestSessions,      setGuestSessions]      = useState<GuestSessionItem[]>([]);
  const [totalGuestSessions, setTotalGuestSessions] = useState(0);
  const [guestLoading,       setGuestLoading]       = useState(false);
  const [guestPage,          setGuestPage]          = useState(0);

  // Deleted Accounts State
  const [deletedUsers,      setDeletedUsers]      = useState<DeletedUserRecord[]>([]);
  const [totalDeletedUsers, setTotalDeletedUsers] = useState(0);
  const [deletedLoading,    setDeletedLoading]    = useState(false);
  const [deletedPage,       setDeletedPage]       = useState(0);

  const [actionLoading, setActionLoading] = useState(false);
  const [toastMessage,  setToastMessage]  = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const searchDebounce = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [dialog, setDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
    confirmText: string;
    variant: "danger" | "warning" | "info";
    onConfirm: () => void;
  }>({
    isOpen: false, title: "", description: "",
    confirmText: "", variant: "danger", onConfirm: () => {},
  });

  const fetchUsers = useCallback(async (pg: number, search: string, filter: FilterType) => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(pg * PAGE_SIZE) });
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
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(pg * PAGE_SIZE) });
      const res = await api.get(`/admin/guest-sessions?${params.toString()}`);
      setGuestSessions(res.data.sessions || []);
      setTotalGuestSessions(res.data.total_guest_sessions || 0);
    } catch (err) {
      console.error("Failed to fetch guest sessions", err);
    } finally {
      setGuestLoading(false);
    }
  }, []);

  const fetchDeletedUsers = useCallback(async (pg: number) => {
    setDeletedLoading(true);
    try {
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(pg * PAGE_SIZE) });
      const res = await api.get(`/admin/deleted-users?${params.toString()}`);
      setDeletedUsers(res.data.items || []);
      setTotalDeletedUsers(res.data.total || 0);
    } catch (err) {
      console.error("Failed to fetch deleted users", err);
    } finally {
      setDeletedLoading(false);
    }
  }, []);

  useEffect(() => {
    if (activeTab === "users") {
      fetchUsers(page, searchTerm, filterType);
    } else if (activeTab === "guests") {
      fetchGuestSessions(guestPage);
    } else if (activeTab === "deleted") {
      fetchDeletedUsers(deletedPage);
    }
  }, [page, filterType, activeTab, guestPage, deletedPage]); // eslint-disable-line

  const handleSearchChange = (value: string) => {
    setSearchTerm(value);
    if (searchDebounce.current) clearTimeout(searchDebounce.current);
    searchDebounce.current = setTimeout(() => {
      setPage(0);
      fetchUsers(0, value, filterType);
    }, 400);
  };

  const handleFilterChange = (f: FilterType) => { setFilterType(f); setPage(0); };

  const openDialog = (
    title: string, description: string, confirmText: string,
    variant: "danger" | "warning" | "info", onConfirm: () => void
  ) => setDialog({ isOpen: true, title, description, confirmText, variant, onConfirm });

  const closeDialog = () => setDialog((prev) => ({ ...prev, isOpen: false }));

  const executeTogglePremium = async (user: AdminUser) => {
    const newPremium = !user.is_premium;
    setActionLoading(true);
    try {
      await api.put(`/admin/users/${user.id}/premium`, { is_premium: newPremium });
      setUsers((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_premium: newPremium } : u)));
      setToastMessage({ msg: `VIP status ${newPremium ? "granted to" : "revoked from"} ${user.email}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to update VIP status.", type: "error" });
    } finally {
      setActionLoading(false);
      closeDialog();
    }
  };

  const executeToggleSuperuser = async (user: AdminUser) => {
    const newSuperuser = !user.is_superuser;
    setActionLoading(true);
    try {
      await api.put(`/admin/users/${user.id}/superuser`, { is_superuser: newSuperuser });
      setUsers((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_superuser: newSuperuser } : u)));
      setToastMessage({ msg: `Superuser status updated for ${user.email}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to update superuser status.", type: "error" });
    } finally {
      setActionLoading(false);
      closeDialog();
    }
  };

  const executeToggleStatus = async (user: AdminUser) => {
    const newStatus = !user.is_active;
    setActionLoading(true);
    try {
      await api.put(`/admin/users/${user.id}/status`, { is_active: newStatus });
      setUsers((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_active: newStatus } : u)));
      setToastMessage({ msg: `User ${user.email} ${newStatus ? "unbanned" : "banned"}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to update user status.", type: "error" });
    } finally {
      setActionLoading(false);
      closeDialog();
    }
  };

  const executeDeleteUser = async (user: AdminUser) => {
    setActionLoading(true);
    try {
      await api.delete(`/admin/users/${user.id}`);
      setUsers((prev) => prev.filter((u) => u.id !== user.id));
      setToastMessage({ msg: `User ${user.email} permanently deleted.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: err.response?.data?.detail || "Failed to delete user.", type: "error" });
    } finally {
      setActionLoading(false);
      closeDialog();
    }
  };

  const exportUsersCSV = () => {
    if (!users || users.length === 0) return;
    const headers = ["ID", "Email", "Full Name", "Is Premium", "Is Superuser", "Is Active", "OAuth Provider", "Tokens Used"];
    const rows = users.map((u) => [
      `"${u.id}"`, `"${u.email}"`, `"${u.full_name || ""}"`,
      u.is_premium ? "VIP" : "Standard", u.is_superuser ? "Admin" : "User",
      u.is_active ? "Active" : "Banned", u.has_google_account ? "Google" : "Email",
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

  const totalPages      = Math.ceil(total / PAGE_SIZE);
  const totalGuestPages = Math.ceil(totalGuestSessions / PAGE_SIZE);
  const isLoading       = activeTab === "users" ? loading : guestLoading;

  const thClass = "px-4 py-3 text-[10px] font-semibold uppercase tracking-wide text-zinc-500";
  const trClass = "hover:bg-[var(--table-row-hover)] transition-colors";

  // Pagination component
  const Pagination = ({
    curPage, totalPg, onPrev, onNext, isLoad,
    itemStart, itemEnd, itemTotal,
  }: {
    curPage: number; totalPg: number; onPrev: () => void; onNext: () => void; isLoad: boolean;
    itemStart: number; itemEnd: number; itemTotal: number;
  }) => (
    <div className="flex items-center justify-between px-4 py-3 border-t border-[var(--border)] text-xs text-zinc-500">
      <span>Showing {itemStart}–{itemEnd} of {itemTotal}</span>
      <div className="flex items-center gap-1.5">
        <button
          onClick={onPrev}
          disabled={curPage === 0 || isLoad}
          className="p-1.5 rounded-lg border border-[var(--border)] hover:border-indigo-500/40 disabled:opacity-40 transition-all"
          aria-label="Previous page"
        >
          <ChevronLeft className="w-3.5 h-3.5" />
        </button>
        <span className="px-3 py-1 rounded-lg bg-zinc-900 border border-[var(--border)]">
          {curPage + 1} / {totalPg}
        </span>
        <button
          onClick={onNext}
          disabled={curPage >= totalPg - 1 || isLoad}
          className="p-1.5 rounded-lg border border-[var(--border)] hover:border-indigo-500/40 disabled:opacity-40 transition-all"
          aria-label="Next page"
        >
          <ChevronRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );

  return (
    <div className="space-y-6 w-full">
      <PageHeader
        title="User Accounts"
        description="Monitor registered users, manage roles and account status, and review anonymous guest trial sessions."
        eyebrow="Identity & Access Management"
        icon={<Users className="w-5 h-5" />}
        actions={
          <>
            <Button
              variant="success"
              size="sm"
              icon={<Download className="w-3.5 h-3.5" />}
              disabled={users.length === 0}
              onClick={exportUsersCSV}
            >
              Export CSV
            </Button>
            <Button
              variant="outline"
              size="sm"
              loading={isLoading}
              icon={<RefreshCw className="w-3.5 h-3.5" />}
              onClick={() => {
                if (activeTab === "users") fetchUsers(page, searchTerm, filterType);
                else if (activeTab === "guests") fetchGuestSessions(guestPage);
                else if (activeTab === "deleted") fetchDeletedUsers(deletedPage);
              }}
            >
              Refresh
            </Button>
          </>
        }
      />

      {/* Tabs */}
      <div className="flex items-center gap-1 p-1 rounded-xl bg-[var(--surface)] border border-[var(--border)] w-fit">
        <button
          onClick={() => setActiveTab("users")}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
            activeTab === "users"
              ? "bg-indigo-600 text-white shadow-sm"
              : "text-zinc-400 hover:text-white hover:bg-zinc-800/60"
          }`}
        >
          <Users className="w-3.5 h-3.5" />
          Registered Users
          <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
            activeTab === "users" ? "bg-white/20" : "bg-zinc-800 text-zinc-500"
          }`}>{total}</span>
        </button>
        <button
          onClick={() => setActiveTab("guests")}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
            activeTab === "guests"
              ? "bg-indigo-600 text-white shadow-sm"
              : "text-zinc-400 hover:text-white hover:bg-zinc-800/60"
          }`}
        >
          <Sparkles className="w-3.5 h-3.5" />
          Guest Sessions
          <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
            activeTab === "guests" ? "bg-white/20" : "bg-zinc-800 text-zinc-500"
          }`}>{totalGuestSessions}</span>
        </button>
        <button
          onClick={() => setActiveTab("deleted")}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
            activeTab === "deleted"
              ? "bg-rose-600 text-white shadow-sm"
              : "text-zinc-400 hover:text-white hover:bg-zinc-800/60"
          }`}
        >
          <Trash2 className="w-3.5 h-3.5" />
          Deleted Accounts (Silently Stored)
          <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
            activeTab === "deleted" ? "bg-white/20" : "bg-zinc-800 text-zinc-500"
          }`}>{totalDeletedUsers}</span>
        </button>
      </div>

      {/* ── USERS TAB ─────────────────────────────────────────────────────── */}
      {activeTab === "users" && (
        <div className="space-y-4">
          {/* Search & Filter Bar */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-4 rounded-2xl bg-[var(--surface)] border border-[var(--border)]">
            <div className="relative w-full sm:w-72">
              <Search className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search email or name..."
                value={searchTerm}
                onChange={(e) => handleSearchChange(e.target.value)}
                className="admin-input pl-9"
              />
            </div>
            <div className="flex items-center gap-1.5 flex-wrap">
              {FILTERS.map((f) => (
                <button
                  key={f.id}
                  onClick={() => handleFilterChange(f.id)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                    filterType === f.id
                      ? "bg-indigo-600 text-white border border-indigo-500/30"
                      : "bg-zinc-900/60 text-zinc-400 border border-[var(--border)] hover:text-white hover:border-zinc-600"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          {/* Users Table */}
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden">
            {loading ? (
              <LoadingState message="Loading user records..." />
            ) : users.length === 0 ? (
              <EmptyState
                icon={<Users className="w-5 h-5" />}
                title="No Users Found"
                description="No user records match your current search or filter criteria."
              />
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)]">
                      <tr>
                        <th className={thClass}>User</th>
                        <th className={thClass}>VIP</th>
                        <th className={thClass}>Role</th>
                        <th className={thClass}>Status</th>
                        <th className={thClass}>Auth</th>
                        <th className={thClass}>Usage</th>
                        <th className={`${thClass} text-right`}>Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--border)]">
                      {users.map((u) => (
                        <tr key={u.id} className={trClass}>
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-3">
                              <div className="w-8 h-8 rounded-full bg-indigo-600/30 border border-indigo-500/30 text-indigo-300 font-bold flex items-center justify-center text-xs flex-shrink-0">
                                {u.email.substring(0, 1).toUpperCase()}
                              </div>
                              <div className="min-w-0">
                                <span className="font-medium text-white block truncate max-w-[180px]">{u.email}</span>
                                <span className="text-[11px] text-zinc-500 truncate block">{u.full_name || "—"}</span>
                              </div>
                            </div>
                          </td>
                          <td className="px-4 py-3">
                            {u.is_premium
                              ? <Badge variant="premium" dot><Crown className="w-3 h-3" /> VIP</Badge>
                              : <Badge variant="muted">Free</Badge>
                            }
                          </td>
                          <td className="px-4 py-3">
                            {u.is_superuser
                              ? <Badge variant="admin" dot><Shield className="w-3 h-3" /> Admin</Badge>
                              : <Badge variant="muted"><UserIcon className="w-3 h-3" /> User</Badge>
                            }
                          </td>
                          <td className="px-4 py-3">
                            {u.is_active
                              ? <Badge variant="success" dot>Active</Badge>
                              : <Badge variant="destructive" dot>Banned</Badge>
                            }
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex flex-col gap-1 items-start">
                              {u.has_google_account
                                ? <Badge variant="info">Google</Badge>
                                : <Badge variant="muted">Email</Badge>
                              }
                              {u.has_fcm_token ? (
                                <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                                  <Bell className="w-2.5 h-2.5 text-emerald-400" /> Push Ready
                                </span>
                              ) : (
                                <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] text-zinc-500 bg-white/5 border border-white/10">
                                  No FCM
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-1 text-zinc-300">
                              <Cpu className="w-3 h-3 text-zinc-500 flex-shrink-0" />
                              <span>{u.total_tokens_used.toLocaleString()}</span>
                            </div>
                            <span className="text-[11px] text-zinc-600">{u.total_conversations} chats</span>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex items-center justify-end gap-1">
                              {/* Toggle Admin */}
                              <button
                                onClick={() => openDialog(
                                  u.is_superuser ? "Revoke Superuser Status" : "Promote to Admin",
                                  u.is_superuser
                                    ? `Revoke Superuser Admin status from '${u.email}'?`
                                    : `Promote '${u.email}' to Superuser Admin? They will have full administrative access.`,
                                  u.is_superuser ? "Revoke Admin" : "Promote to Admin",
                                  u.is_superuser ? "warning" : "info",
                                  () => executeToggleSuperuser(u)
                                )}
                                disabled={actionLoading}
                                title={u.is_superuser ? "Revoke Admin" : "Grant Admin"}
                                className={`p-1.5 rounded-lg border transition-all ${
                                  u.is_superuser
                                    ? "bg-indigo-500/15 text-indigo-400 border-indigo-500/30 hover:bg-rose-500/15 hover:text-rose-400 hover:border-rose-500/30"
                                    : "text-zinc-500 border-[var(--border)] hover:bg-indigo-500/15 hover:text-indigo-400 hover:border-indigo-500/30"
                                } disabled:opacity-40`}
                                aria-label={u.is_superuser ? "Revoke admin" : "Grant admin"}
                              >
                                <Shield className="w-3.5 h-3.5" />
                              </button>

                              {/* Toggle VIP */}
                              <button
                                onClick={() => openDialog(
                                  u.is_premium ? "Revoke VIP Status" : "Grant VIP Status",
                                  u.is_premium
                                    ? `Revoke VIP Premium from '${u.email}'?`
                                    : `Grant VIP Premium to '${u.email}'? They'll bypass ads and message limits.`,
                                  u.is_premium ? "Revoke VIP" : "Grant VIP",
                                  u.is_premium ? "warning" : "info",
                                  () => executeTogglePremium(u)
                                )}
                                disabled={actionLoading}
                                title={u.is_premium ? "Revoke VIP" : "Grant VIP"}
                                className={`p-1.5 rounded-lg border transition-all ${
                                  u.is_premium
                                    ? "bg-amber-500/15 text-amber-400 border-amber-500/30 hover:bg-zinc-800 hover:text-zinc-400 hover:border-zinc-700"
                                    : "text-zinc-500 border-[var(--border)] hover:bg-amber-500/15 hover:text-amber-400 hover:border-amber-500/30"
                                } disabled:opacity-40`}
                                aria-label={u.is_premium ? "Revoke VIP" : "Grant VIP"}
                              >
                                <Crown className="w-3.5 h-3.5" />
                              </button>

                              {/* Ban / Unban */}
                              <button
                                onClick={() => openDialog(
                                  u.is_active ? "Ban Account" : "Unban Account",
                                  u.is_active
                                    ? `Ban '${u.email}'? They will no longer be able to log in.`
                                    : `Restore access for '${u.email}'?`,
                                  u.is_active ? "Ban User" : "Unban User",
                                  u.is_active ? "warning" : "info",
                                  () => executeToggleStatus(u)
                                )}
                                disabled={actionLoading || u.is_superuser}
                                title={u.is_active ? "Ban" : "Unban"}
                                className={`p-1.5 rounded-lg border transition-all ${
                                  u.is_active
                                    ? "text-zinc-500 border-[var(--border)] hover:bg-rose-500/15 hover:text-rose-400 hover:border-rose-500/30"
                                    : "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
                                } disabled:opacity-40`}
                                aria-label={u.is_active ? "Ban user" : "Unban user"}
                              >
                                {u.is_active ? <UserX className="w-3.5 h-3.5" /> : <UserCheck className="w-3.5 h-3.5" />}
                              </button>

                              {/* Delete */}
                              <button
                                onClick={() => openDialog(
                                  "Permanently Delete User",
                                  `DANGER: Permanently delete '${u.email}'? This purges all chat history and personal data and cannot be undone.`,
                                  "Permanently Delete",
                                  "danger",
                                  () => executeDeleteUser(u)
                                )}
                                disabled={actionLoading || u.is_superuser}
                                title="Delete user"
                                className="p-1.5 rounded-lg border border-[var(--border)] text-zinc-500 hover:bg-rose-500/15 hover:text-rose-400 hover:border-rose-500/30 transition-all disabled:opacity-40"
                                aria-label="Delete user"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {totalPages > 1 && (
                  <Pagination
                    curPage={page} totalPg={totalPages} isLoad={loading}
                    onPrev={() => setPage((p) => Math.max(0, p - 1))}
                    onNext={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                    itemStart={page * PAGE_SIZE + 1}
                    itemEnd={Math.min((page + 1) * PAGE_SIZE, total)}
                    itemTotal={total}
                  />
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* ── GUESTS TAB ─────────────────────────────────────────────────────── */}
      {activeTab === "guests" && (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden">
          {guestLoading ? (
            <LoadingState message="Loading guest sessions..." />
          ) : guestSessions.length === 0 ? (
            <EmptyState
              icon={<Sparkles className="w-5 h-5" />}
              title="No Guest Sessions"
              description="Anonymous guest trial sessions will appear here as users start trial chats."
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)]">
                    <tr>
                      <th className={thClass}>Session ID</th>
                      <th className={thClass}>Replies Used</th>
                      <th className={thClass}>Conversion</th>
                      <th className={thClass}>Created</th>
                      <th className={thClass}>Last Active</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {guestSessions.map((s) => (
                      <tr key={s.id} className={trClass}>
                        <td className="px-4 py-3 font-mono text-zinc-400 text-[11px]">
                          {s.id.substring(0, 18)}…
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant="info">{s.ai_replies_used} replies</Badge>
                        </td>
                        <td className="px-4 py-3">
                          {s.is_converted
                            ? <Badge variant="success" dot><CheckCircle2 className="w-3 h-3" /> Converted</Badge>
                            : <Badge variant="muted">Visitor</Badge>
                          }
                        </td>
                        <td className="px-4 py-3 text-zinc-500 text-[11px]">
                          {new Date(s.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 text-zinc-500 text-[11px]">
                          {new Date(s.last_seen_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {totalGuestPages > 1 && (
                <Pagination
                  curPage={guestPage} totalPg={totalGuestPages} isLoad={guestLoading}
                  onPrev={() => setGuestPage((p) => Math.max(0, p - 1))}
                  onNext={() => setGuestPage((p) => Math.min(totalGuestPages - 1, p + 1))}
                  itemStart={guestPage * PAGE_SIZE + 1}
                  itemEnd={Math.min((guestPage + 1) * PAGE_SIZE, totalGuestSessions)}
                  itemTotal={totalGuestSessions}
                />
              )}
            </>
          )}
        </div>
      )}

      {/* ── DELETED ACCOUNTS TAB ────────────────────────────────────────────── */}
      {activeTab === "deleted" && (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden">
          {deletedLoading ? (
            <LoadingState message="Loading silently archived deleted user emails..." />
          ) : deletedUsers.length === 0 ? (
            <EmptyState
              icon={<Trash2 className="w-5 h-5 text-rose-400" />}
              title="No Deleted User Records"
              description="No user account emails have been archived yet."
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-[var(--border)] bg-zinc-900/40">
                      <th className={thClass}>User Email</th>
                      <th className={thClass}>Original User ID</th>
                      <th className={thClass}>Deletion Requested</th>
                      <th className={thClass}>Permanently Purged</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {deletedUsers.map((d) => (
                      <tr key={d.id} className={trClass}>
                        <td className="px-4 py-3 font-semibold text-rose-300">
                          {d.email}
                        </td>
                        <td className="px-4 py-3 font-mono text-zinc-500 text-[11px]">
                          {d.original_user_id || "—"}
                        </td>
                        <td className="px-4 py-3 text-zinc-400 text-[11px]">
                          {d.deletion_requested_at ? new Date(d.deletion_requested_at).toLocaleString() : "—"}
                        </td>
                        <td className="px-4 py-3 text-zinc-400 text-[11px]">
                          {new Date(d.permanently_deleted_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {Math.ceil(totalDeletedUsers / PAGE_SIZE) > 1 && (
                <Pagination
                  curPage={deletedPage} totalPg={Math.ceil(totalDeletedUsers / PAGE_SIZE)} isLoad={deletedLoading}
                  onPrev={() => setDeletedPage((p) => Math.max(0, p - 1))}
                  onNext={() => setDeletedPage((p) => Math.min(Math.ceil(totalDeletedUsers / PAGE_SIZE) - 1, p + 1))}
                  itemStart={deletedPage * PAGE_SIZE + 1}
                  itemEnd={Math.min((deletedPage + 1) * PAGE_SIZE, totalDeletedUsers)}
                  itemTotal={totalDeletedUsers}
                />
              )}
            </>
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
        onClose={closeDialog}
      />

      <Toast
        message={toastMessage?.msg ?? null}
        type={toastMessage?.type}
        onClose={() => setToastMessage(null)}
      />
    </div>
  );
}
