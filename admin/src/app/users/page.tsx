"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { api, AdminUser, DeletedUserRecord, formatApiError } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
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
  ChevronLeft,
  ChevronRight,
  Sparkles,
  Download,
  Bell,
  X,
  MessageSquare,
  Mail,
  Calendar,
  ExternalLink,
  ShieldAlert,
} from "lucide-react";

type FilterType = "all" | "active" | "banned" | "verified" | "google" | "premium";
type MainTab = "users" | "guests" | "deleted";

interface GuestSessionItem {
  id: string;
  ai_replies_used: number;
  is_converted: boolean;
  converted_user_id: string | null;
  converted_at: string | null;
  created_at: string;
  last_seen_at: string;
}

const PAGE_SIZE = 10;

const FILTERS: { id: FilterType; label: string }[] = [
  { id: "all", label: "All Users" },
  { id: "premium", label: "VIP Only" },
  { id: "active", label: "Active" },
  { id: "banned", label: "Banned" },
  { id: "verified", label: "Verified" },
  { id: "google", label: "Google OAuth" },
];

export default function UserManagementPage() {
  const [activeTab, setActiveTab] = useState<MainTab>("users");

  // Registered Users State
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [searchTerm, setSearchTerm] = useState("");
  const [filterType, setFilterType] = useState<FilterType>("all");

  // Selected user for inspection drawer
  const [selectedUser, setSelectedUser] = useState<AdminUser | null>(null);

  // Guest Sessions State
  const [guestSessions, setGuestSessions] = useState<GuestSessionItem[]>([]);
  const [totalGuestSessions, setTotalGuestSessions] = useState(0);
  const [guestLoading, setGuestLoading] = useState(false);
  const [guestPage, setGuestPage] = useState(0);

  // Deleted Accounts State
  const [deletedUsers, setDeletedUsers] = useState<DeletedUserRecord[]>([]);
  const [totalDeletedUsers, setTotalDeletedUsers] = useState(0);
  const [deletedLoading, setDeletedLoading] = useState(false);
  const [deletedPage, setDeletedPage] = useState(0);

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
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(pg * PAGE_SIZE) });
      if (search.trim()) params.append("search", search.trim());
      if (filter !== "all") params.append("filter", filter);
      const res = await api.get(`/admin/users?${params.toString()}`);
      const data: AdminUser[] = res.data;
      setUsers(data);
      const headerTotal = res.headers?.["x-total-count"];
      setTotal(headerTotal ? parseInt(headerTotal) : pg * PAGE_SIZE + data.length);
    } catch (err: any) {
      console.error("Failed to fetch users", err);
      setToastMessage({ msg: formatApiError(err, "Failed to load user directory."), type: "error" });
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
    } catch (err: any) {
      console.error("Failed to fetch guest sessions", err);
      setToastMessage({ msg: formatApiError(err, "Failed to load guest sessions."), type: "error" });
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
    } catch (err: any) {
      console.error("Failed to fetch deleted users", err);
      setToastMessage({ msg: formatApiError(err, "Failed to load deleted accounts archive."), type: "error" });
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
    }, 300);
  };

  const handleFilterChange = (f: FilterType) => {
    setFilterType(f);
    setPage(0);
  };

  const openDialog = (
    title: string,
    description: string,
    confirmText: string,
    variant: "danger" | "warning" | "info",
    onConfirm: () => void
  ) => setDialog({ isOpen: true, title, description, confirmText, variant, onConfirm });

  const closeDialog = () => setDialog((prev) => ({ ...prev, isOpen: false }));

  const executeTogglePremium = async (user: AdminUser) => {
    const newPremium = !user.is_premium;
    setActionLoading(true);
    try {
      await api.put(`/admin/users/${user.id}/premium`, { is_premium: newPremium });
      setUsers((prev) => prev.map((u) => (u.id === user.id ? { ...u, is_premium: newPremium } : u)));
      if (selectedUser?.id === user.id) setSelectedUser((prev) => prev ? { ...prev, is_premium: newPremium } : null);
      setToastMessage({ msg: `VIP status ${newPremium ? "granted to" : "revoked from"} ${user.email}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: formatApiError(err, "Failed to update VIP status."), type: "error" });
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
      if (selectedUser?.id === user.id) setSelectedUser((prev) => prev ? { ...prev, is_superuser: newSuperuser } : null);
      setToastMessage({ msg: `Superuser status updated for ${user.email}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: formatApiError(err, "Failed to update superuser status."), type: "error" });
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
      if (selectedUser?.id === user.id) setSelectedUser((prev) => prev ? { ...prev, is_active: newStatus } : null);
      setToastMessage({ msg: `User ${user.email} ${newStatus ? "unbanned" : "banned"}.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: formatApiError(err, "Failed to update user status."), type: "error" });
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
      if (selectedUser?.id === user.id) setSelectedUser(null);
      setToastMessage({ msg: `User ${user.email} permanently deleted.`, type: "success" });
    } catch (err: any) {
      setToastMessage({ msg: formatApiError(err, "Failed to delete user."), type: "error" });
    } finally {
      setActionLoading(false);
      closeDialog();
    }
  };

  const exportUsersCSV = () => {
    if (!users || users.length === 0) return;
    const headers = ["ID", "Email", "Full Name", "Is Premium", "Is Superuser", "Is Active", "OAuth Provider", "Tokens Used", "Conversations"];
    const rows = users.map((u) => [
      `"${u.id}"`,
      `"${u.email}"`,
      `"${u.full_name || ""}"`,
      u.is_premium ? "VIP" : "Standard",
      u.is_superuser ? "Admin" : "User",
      u.is_active ? "Active" : "Banned",
      u.has_google_account ? "Google" : "Email",
      u.total_tokens_used,
      u.total_conversations,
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

  const totalPages = Math.ceil(total / PAGE_SIZE);
  const totalGuestPages = Math.ceil(totalGuestSessions / PAGE_SIZE);
  const isLoading = activeTab === "users" ? loading : activeTab === "guests" ? guestLoading : deletedLoading;

  const vipCount = users.filter((u) => u.is_premium).length;
  const activeCount = users.filter((u) => u.is_active).length;

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Top Control & Header Bar ────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              User Directory & Identity
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              Live V2
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Manage subscriber roles, monitor token usage, review anonymous guest funnels, and audit account states.
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <Button
            variant="outline"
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
        </div>
      </div>

      {/* ─── Top Summary Metric Chips ────────────────────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between shadow-xs">
          <div>
            <span className="text-[11px] text-[var(--muted)] font-medium block">Total Users</span>
            <span className="text-lg font-bold text-[var(--foreground)] font-mono">
              {total.toLocaleString()}
            </span>
          </div>
          <div className="w-8 h-8 rounded-lg bg-blue-500/10 text-blue-500 flex items-center justify-center">
            <Users className="w-4 h-4" />
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between shadow-xs">
          <div>
            <span className="text-[11px] text-[var(--muted)] font-medium block">VIP Subscribers</span>
            <span className="text-lg font-bold text-amber-500 font-mono">
              {vipCount.toLocaleString()}
            </span>
          </div>
          <div className="w-8 h-8 rounded-lg bg-amber-500/10 text-amber-500 flex items-center justify-center">
            <Crown className="w-4 h-4" />
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between shadow-xs">
          <div>
            <span className="text-[11px] text-[var(--muted)] font-medium block">Active Accounts</span>
            <span className="text-lg font-bold text-emerald-500 font-mono">
              {activeCount.toLocaleString()}
            </span>
          </div>
          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-500 flex items-center justify-center">
            <UserCheck className="w-4 h-4" />
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between shadow-xs">
          <div>
            <span className="text-[11px] text-[var(--muted)] font-medium block">Guest Sessions</span>
            <span className="text-lg font-bold text-indigo-500 font-mono">
              {totalGuestSessions.toLocaleString()}
            </span>
          </div>
          <div className="w-8 h-8 rounded-lg bg-indigo-500/10 text-indigo-500 flex items-center justify-center">
            <Sparkles className="w-4 h-4" />
          </div>
        </div>
      </div>

      {/* ─── Navigation Tabs ─────────────────────────────────────────────── */}
      <div className="flex items-center p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] gap-1 w-fit">
        <button
          onClick={() => setActiveTab("users")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeTab === "users"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <Users className="w-3.5 h-3.5 text-indigo-500" />
          <span>Registered Users</span>
          <span className="px-1.5 py-0.2 rounded-md bg-[var(--surface-input)] text-[10px] font-mono text-[var(--muted)] border border-[var(--border)]">
            {total}
          </span>
        </button>

        <button
          onClick={() => setActiveTab("guests")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeTab === "guests"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <Sparkles className="w-3.5 h-3.5 text-amber-500" />
          <span>Guest Sessions</span>
          <span className="px-1.5 py-0.2 rounded-md bg-[var(--surface-input)] text-[10px] font-mono text-[var(--muted)] border border-[var(--border)]">
            {totalGuestSessions}
          </span>
        </button>

        <button
          onClick={() => setActiveTab("deleted")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeTab === "deleted"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <Trash2 className="w-3.5 h-3.5 text-rose-500" />
          <span>Deleted Archive</span>
          <span className="px-1.5 py-0.2 rounded-md bg-[var(--surface-input)] text-[10px] font-mono text-[var(--muted)] border border-[var(--border)]">
            {totalDeletedUsers}
          </span>
        </button>
      </div>

      {/* ─── USERS TAB ──────────────────────────────────────────────────────── */}
      {activeTab === "users" && (
        <div className="space-y-4">
          {/* Search & Filter Toolbar */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="relative w-full sm:w-80">
              <Search className="w-4 h-4 text-[var(--muted-soft)] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search by email, name or ID..."
                value={searchTerm}
                onChange={(e) => handleSearchChange(e.target.value)}
                className="w-full pl-9 pr-8 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] placeholder:text-[var(--muted-soft)] text-xs focus:border-indigo-500 outline-none transition-all"
              />
              {searchTerm && (
                <button
                  onClick={() => handleSearchChange("")}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--muted-soft)] hover:text-[var(--foreground)]"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            {/* Filter Pills */}
            <div className="flex items-center gap-1.5 flex-wrap">
              {FILTERS.map((f) => (
                <button
                  key={f.id}
                  onClick={() => handleFilterChange(f.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    filterType === f.id
                      ? "bg-indigo-600 text-white font-semibold shadow-xs"
                      : "bg-[var(--surface-input)] text-[var(--muted)] border border-[var(--border)] hover:text-[var(--foreground)]"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          {/* Shimmer Progress bar when loading */}
          {loading && (
            <div className="w-full h-1 bg-indigo-500/10 rounded-full overflow-hidden relative -mt-2">
              <div className="h-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-indigo-500 shimmer w-full" />
            </div>
          )}

          {/* Users Table */}
          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] shadow-xs overflow-hidden">
            {loading && users.length === 0 ? (
              <div className="p-6 space-y-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="h-12 rounded-lg bg-[var(--surface-input)] animate-pulse" />
                ))}
              </div>
            ) : users.length === 0 ? (
              <EmptyState
                icon={<Users className="w-5 h-5" />}
                title="No Users Found"
                description="No user records match your current search query or filter selection."
              />
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                      <tr>
                        <th className="px-4 py-3">User & Identity</th>
                        <th className="px-4 py-3">Plan</th>
                        <th className="px-4 py-3">Role</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Auth / Push</th>
                        <th className="px-4 py-3">AI Consumption</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--border)]">
                      {users.map((u) => (
                        <tr
                          key={u.id}
                          onClick={() => setSelectedUser(u)}
                          className="hover:bg-[var(--table-row-hover)] transition-colors cursor-pointer group"
                        >
                          {/* User email & avatar */}
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-3">
                              <div className="w-8 h-8 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-600 dark:text-indigo-400 font-bold flex items-center justify-center text-xs shrink-0">
                                {u.email.substring(0, 1).toUpperCase()}
                              </div>
                              <div className="min-w-0">
                                <span className="font-semibold text-[var(--foreground)] block truncate max-w-[200px]">
                                  {u.email}
                                </span>
                                <span className="text-[11px] text-[var(--muted-soft)] truncate block">
                                  {u.full_name || "—"}
                                </span>
                              </div>
                            </div>
                          </td>

                          {/* VIP status */}
                          <td className="px-4 py-3">
                            {u.is_premium ? (
                              <Badge variant="premium" dot>
                                <Crown className="w-3 h-3" /> VIP
                              </Badge>
                            ) : (
                              <Badge variant="muted">Free Tier</Badge>
                            )}
                          </td>

                          {/* Role */}
                          <td className="px-4 py-3">
                            {u.is_superuser ? (
                              <Badge variant="admin" dot>
                                <Shield className="w-3 h-3" /> Admin
                              </Badge>
                            ) : (
                              <Badge variant="muted">
                                <UserIcon className="w-3 h-3" /> Standard
                              </Badge>
                            )}
                          </td>

                          {/* Account status */}
                          <td className="px-4 py-3">
                            {u.is_active ? (
                              <Badge variant="success" dot>
                                Active
                              </Badge>
                            ) : (
                              <Badge variant="destructive" dot>
                                Banned
                              </Badge>
                            )}
                          </td>

                          {/* Auth & FCM */}
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-1.5 flex-wrap">
                              {u.has_google_account ? (
                                <Badge variant="info">Google</Badge>
                              ) : (
                                <Badge variant="muted">Email</Badge>
                              )}
                              {u.has_fcm_token ? (
                                <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                                  <Bell className="w-2.5 h-2.5" /> Push
                                </span>
                              ) : (
                                <span className="text-[10px] text-[var(--muted-soft)]">No FCM</span>
                              )}
                            </div>
                          </td>

                          {/* Usage metrics */}
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-1 text-[var(--foreground)] font-mono font-medium">
                              <Cpu className="w-3 h-3 text-indigo-500 shrink-0" />
                              <span>{u.total_tokens_used.toLocaleString()}</span>
                            </div>
                            <span className="text-[11px] text-[var(--muted-soft)]">
                              {u.total_conversations} conversations
                            </span>
                          </td>

                          {/* Actions */}
                          <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                            <div className="flex items-center justify-end gap-1">
                              {/* Toggle Admin */}
                              <button
                                onClick={() =>
                                  openDialog(
                                    u.is_superuser ? "Revoke Superuser Status" : "Promote to Admin",
                                    u.is_superuser
                                      ? `Revoke Superuser Admin status from '${u.email}'?`
                                      : `Promote '${u.email}' to Superuser Admin? They will have full administrative access.`,
                                    u.is_superuser ? "Revoke Admin" : "Promote to Admin",
                                    u.is_superuser ? "warning" : "info",
                                    () => executeToggleSuperuser(u)
                                  )
                                }
                                disabled={actionLoading}
                                title={u.is_superuser ? "Revoke Admin" : "Grant Admin"}
                                className={`p-1.5 rounded-lg border transition-all ${
                                  u.is_superuser
                                    ? "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border-indigo-500/20 hover:bg-rose-500/10 hover:text-rose-500 hover:border-rose-500/20"
                                    : "text-[var(--muted-soft)] border-[var(--border)] hover:bg-indigo-500/10 hover:text-indigo-600 hover:border-indigo-500/20"
                                } disabled:opacity-40`}
                              >
                                <Shield className="w-3.5 h-3.5" />
                              </button>

                              {/* Toggle VIP */}
                              <button
                                onClick={() =>
                                  openDialog(
                                    u.is_premium ? "Revoke VIP Status" : "Grant VIP Status",
                                    u.is_premium
                                      ? `Revoke VIP Premium from '${u.email}'?`
                                      : `Grant VIP Premium to '${u.email}'? They'll bypass ads and message limits.`,
                                    u.is_premium ? "Revoke VIP" : "Grant VIP",
                                    u.is_premium ? "warning" : "info",
                                    () => executeTogglePremium(u)
                                  )
                                }
                                disabled={actionLoading}
                                title={u.is_premium ? "Revoke VIP" : "Grant VIP"}
                                className={`p-1.5 rounded-lg border transition-all ${
                                  u.is_premium
                                    ? "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20 hover:bg-[var(--surface-hover)]"
                                    : "text-[var(--muted-soft)] border-[var(--border)] hover:bg-amber-500/10 hover:text-amber-600 hover:border-amber-500/20"
                                } disabled:opacity-40`}
                              >
                                <Crown className="w-3.5 h-3.5" />
                              </button>

                              {/* Ban / Unban */}
                              <button
                                onClick={() =>
                                  openDialog(
                                    u.is_active ? "Ban Account" : "Unban Account",
                                    u.is_active
                                      ? `Ban '${u.email}'? They will no longer be able to log in.`
                                      : `Restore access for '${u.email}'?`,
                                    u.is_active ? "Ban User" : "Unban User",
                                    u.is_active ? "warning" : "info",
                                    () => executeToggleStatus(u)
                                  )
                                }
                                disabled={actionLoading || u.is_superuser}
                                title={u.is_active ? "Ban" : "Unban"}
                                className={`p-1.5 rounded-lg border transition-all ${
                                  u.is_active
                                    ? "text-[var(--muted-soft)] border-[var(--border)] hover:bg-rose-500/10 hover:text-rose-600 hover:border-rose-500/20"
                                    : "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
                                } disabled:opacity-40`}
                              >
                                {u.is_active ? <UserX className="w-3.5 h-3.5" /> : <UserCheck className="w-3.5 h-3.5" />}
                              </button>

                              {/* Delete */}
                              <button
                                onClick={() =>
                                  openDialog(
                                    "Permanently Delete User",
                                    `DANGER: Permanently delete '${u.email}'? This purges all chat history and personal data and cannot be undone.`,
                                    "Permanently Delete",
                                    "danger",
                                    () => executeDeleteUser(u)
                                  )
                                }
                                disabled={actionLoading || u.is_superuser}
                                title="Delete user"
                                className="p-1.5 rounded-lg border border-[var(--border)] text-[var(--muted-soft)] hover:bg-rose-500/10 hover:text-rose-600 hover:border-rose-500/20 transition-all disabled:opacity-40"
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

                {/* Pagination */}
                {totalPages > 1 && (
                  <div className="flex items-center justify-between px-4 py-3 border-t border-[var(--border)] text-xs text-[var(--muted)]">
                    <span>
                      Showing {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, total)} of {total}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => setPage((p) => Math.max(0, p - 1))}
                        disabled={page === 0 || loading}
                        className="p-1.5 rounded-lg border border-[var(--border)] hover:border-[var(--border-hover)] disabled:opacity-40 transition-all"
                      >
                        <ChevronLeft className="w-3.5 h-3.5" />
                      </button>
                      <span className="px-2.5 py-1 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] font-mono text-[11px]">
                        {page + 1} / {totalPages}
                      </span>
                      <button
                        onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                        disabled={page >= totalPages - 1 || loading}
                        className="p-1.5 rounded-lg border border-[var(--border)] hover:border-[var(--border-hover)] disabled:opacity-40 transition-all"
                      >
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* ─── GUESTS TAB ─────────────────────────────────────────────────────── */}
      {activeTab === "guests" && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] shadow-xs overflow-hidden">
          {guestLoading && guestSessions.length === 0 ? (
            <div className="p-6 space-y-4">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-12 rounded-lg bg-[var(--surface-input)] animate-pulse" />
              ))}
            </div>
          ) : guestSessions.length === 0 ? (
            <EmptyState
              icon={<Sparkles className="w-5 h-5" />}
              title="No Guest Sessions"
              description="Anonymous guest trial sessions will appear here as visitors start trial conversations."
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                    <tr>
                      <th className="px-4 py-3">Session Identifier</th>
                      <th className="px-4 py-3">AI Quota Consumed</th>
                      <th className="px-4 py-3">Conversion Status</th>
                      <th className="px-4 py-3">Created</th>
                      <th className="px-4 py-3">Last Active</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {guestSessions.map((s) => (
                      <tr key={s.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                        <td className="px-4 py-3 font-mono text-[var(--muted)] text-[11px]">
                          {s.id.substring(0, 20)}…
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant="info">{s.ai_replies_used} replies used</Badge>
                        </td>
                        <td className="px-4 py-3">
                          {s.is_converted ? (
                            <Badge variant="success" dot>
                              <CheckCircle2 className="w-3 h-3" /> Converted
                            </Badge>
                          ) : (
                            <Badge variant="muted">Visitor</Badge>
                          )}
                        </td>
                        <td className="px-4 py-3 text-[var(--muted)] text-[11px]">
                          {new Date(s.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 text-[var(--muted)] text-[11px]">
                          {new Date(s.last_seen_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {totalGuestPages > 1 && (
                <div className="flex items-center justify-between px-4 py-3 border-t border-[var(--border)] text-xs text-[var(--muted)]">
                  <span>
                    Showing {guestPage * PAGE_SIZE + 1}–{Math.min((guestPage + 1) * PAGE_SIZE, totalGuestSessions)} of {totalGuestSessions}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => setGuestPage((p) => Math.max(0, p - 1))}
                      disabled={guestPage === 0 || guestLoading}
                      className="p-1.5 rounded-lg border border-[var(--border)] hover:border-[var(--border-hover)] disabled:opacity-40 transition-all"
                    >
                      <ChevronLeft className="w-3.5 h-3.5" />
                    </button>
                    <span className="px-2.5 py-1 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] font-mono text-[11px]">
                      {guestPage + 1} / {totalGuestPages}
                    </span>
                    <button
                      onClick={() => setGuestPage((p) => Math.min(totalGuestPages - 1, p + 1))}
                      disabled={guestPage >= totalGuestPages - 1 || guestLoading}
                      className="p-1.5 rounded-lg border border-[var(--border)] hover:border-[var(--border-hover)] disabled:opacity-40 transition-all"
                    >
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* ─── DELETED ACCOUNTS TAB ───────────────────────────────────────────── */}
      {activeTab === "deleted" && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] shadow-xs overflow-hidden">
          {deletedLoading && deletedUsers.length === 0 ? (
            <div className="p-6 space-y-4">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-12 rounded-lg bg-[var(--surface-input)] animate-pulse" />
              ))}
            </div>
          ) : deletedUsers.length === 0 ? (
            <EmptyState
              icon={<Trash2 className="w-5 h-5 text-rose-500" />}
              title="No Deleted Accounts"
              description="No user account emails have been archived in the deletion vault."
            />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                    <tr>
                      <th className="px-4 py-3">Archived Email</th>
                      <th className="px-4 py-3">Original User ID</th>
                      <th className="px-4 py-3">Deletion Timestamp</th>
                      <th className="px-4 py-3">Purge Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {deletedUsers.map((d) => (
                      <tr key={d.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                        <td className="px-4 py-3 font-semibold text-rose-600 dark:text-rose-400">
                          {d.email}
                        </td>
                        <td className="px-4 py-3 font-mono text-[var(--muted-soft)] text-[11px]">
                          {d.original_user_id || "—"}
                        </td>
                        <td className="px-4 py-3 text-[var(--muted)] text-[11px]">
                          {d.deletion_requested_at ? new Date(d.deletion_requested_at).toLocaleString() : "—"}
                        </td>
                        <td className="px-4 py-3 text-[var(--muted)] text-[11px]">
                          {new Date(d.permanently_deleted_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {Math.ceil(totalDeletedUsers / PAGE_SIZE) > 1 && (
                <div className="flex items-center justify-between px-4 py-3 border-t border-[var(--border)] text-xs text-[var(--muted)]">
                  <span>
                    Showing {deletedPage * PAGE_SIZE + 1}–{Math.min((deletedPage + 1) * PAGE_SIZE, totalDeletedUsers)} of {totalDeletedUsers}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => setDeletedPage((p) => Math.max(0, p - 1))}
                      disabled={deletedPage === 0 || deletedLoading}
                      className="p-1.5 rounded-lg border border-[var(--border)] hover:border-[var(--border-hover)] disabled:opacity-40 transition-all"
                    >
                      <ChevronLeft className="w-3.5 h-3.5" />
                    </button>
                    <span className="px-2.5 py-1 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] font-mono text-[11px]">
                      {deletedPage + 1} / {Math.ceil(totalDeletedUsers / PAGE_SIZE)}
                    </span>
                    <button
                      onClick={() => setDeletedPage((p) => Math.min(Math.ceil(totalDeletedUsers / PAGE_SIZE) - 1, p + 1))}
                      disabled={deletedPage >= Math.ceil(totalDeletedUsers / PAGE_SIZE) - 1 || deletedLoading}
                      className="p-1.5 rounded-lg border border-[var(--border)] hover:border-[var(--border-hover)] disabled:opacity-40 transition-all"
                    >
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* ─── User Detail Inspection Drawer / Modal ──────────────────────────── */}
      {selectedUser && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[var(--surface-elevated)] border border-[var(--border)] rounded-2xl max-w-lg w-full p-6 space-y-5 shadow-2xl animate-in relative">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-600 dark:text-indigo-400 font-bold flex items-center justify-center text-sm">
                  {selectedUser.email.substring(0, 1).toUpperCase()}
                </div>
                <div>
                  <h3 className="text-base font-bold text-[var(--foreground)] tracking-tight">
                    {selectedUser.email}
                  </h3>
                  <p className="text-xs text-[var(--muted)]">User Profile & Access Inspector</p>
                </div>
              </div>
              <button
                onClick={() => setSelectedUser(null)}
                className="p-1 text-[var(--muted-soft)] hover:text-[var(--foreground)] rounded-lg transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                <span className="text-[10px] text-[var(--muted-soft)] font-medium block">Subscription Tier</span>
                <span className="font-bold text-[var(--foreground)] mt-0.5 block">
                  {selectedUser.is_premium ? "VIP Premium Plan" : "Standard Free Plan"}
                </span>
              </div>

              <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                <span className="text-[10px] text-[var(--muted-soft)] font-medium block">Account State</span>
                <span className="font-bold text-[var(--foreground)] mt-0.5 block">
                  {selectedUser.is_active ? "Active & Authorized" : "Suspended / Banned"}
                </span>
              </div>

              <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                <span className="text-[10px] text-[var(--muted-soft)] font-medium block">Total AI Tokens Used</span>
                <span className="font-bold text-indigo-600 dark:text-indigo-400 font-mono mt-0.5 block">
                  {selectedUser.total_tokens_used.toLocaleString()}
                </span>
              </div>

              <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                <span className="text-[10px] text-[var(--muted-soft)] font-medium block">Active Conversations</span>
                <span className="font-bold text-[var(--foreground)] font-mono mt-0.5 block">
                  {selectedUser.total_conversations} chats
                </span>
              </div>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1.5 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">User ID</span>
                <span className="font-mono text-[var(--foreground)] select-all">{selectedUser.id}</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Full Name</span>
                <span className="text-[var(--foreground)]">{selectedUser.full_name || "Not provided"}</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">Auth Provider</span>
                <span className="text-[var(--foreground)]">{selectedUser.has_google_account ? "Google OAuth 2.0" : "Email & Password"}</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--muted)]">FCM Push Notification Token</span>
                <span className="text-[var(--foreground)]">{selectedUser.has_fcm_token ? "Registered (Active)" : "None"}</span>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-[var(--border)]">
              <Button variant="outline" size="sm" onClick={() => setSelectedUser(null)}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Confirmation Dialog */}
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

      {/* Toast notifications */}
      <Toast
        message={toastMessage?.msg ?? null}
        type={toastMessage?.type}
        onClose={() => setToastMessage(null)}
      />
    </div>
  );
}
