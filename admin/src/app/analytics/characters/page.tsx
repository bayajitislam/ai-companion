"use client";

import { useEffect, useState } from "react";
import { dashboardApi, CharacterAnalyticsItem, CharacterDistributionPoint } from "@/lib/api";
import {
  Sparkles,
  MessageSquare,
  Users,
  Heart,
  TrendingUp,
  RefreshCw,
  Download,
  AlertTriangle,
  Search,
  Filter,
  Trophy,
} from "lucide-react";

const RANGES = [
  { label: "Today", value: "today" },
  { label: "7 Days", value: "7d" },
  { label: "30 Days", value: "30d" },
  { label: "12 Months", value: "12m" },
  { label: "5 Years", value: "5y" },
];

export default function CharactersAnalyticsPage() {
  const [range, setRange] = useState<string>("7d");
  const [characters, setCharacters] = useState<CharacterAnalyticsItem[]>([]);
  const [distribution, setDistribution] = useState<CharacterDistributionPoint[]>([]);
  const [search, setSearch] = useState<string>("");
  const [category, setCategory] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchCharData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, any> = { range };
      if (search.trim()) params.search = search.trim();
      if (category) params.category = category;

      const [charRes, distRes] = await Promise.all([
        dashboardApi.getCharacterAnalytics(params),
        dashboardApi.getCharacterDistribution(),
      ]);

      setCharacters(charRes.data.characters || []);
      setDistribution(distRes.data || []);
    } catch (err: any) {
      console.error("Failed to load character analytics:", err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Failed to load companion engagement analytics."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCharData();
  }, [range, category]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchCharData();
  };

  const totalMessages = characters.reduce((acc, c) => acc + c.messages_count, 0);
  const totalConversations = characters.reduce((acc, c) => acc + c.conversations_count, 0);
  const totalFavorites = characters.reduce((acc, c) => acc + c.favorites_count, 0);

  const exportCSV = () => {
    if (!characters || characters.length === 0) return;
    const headers = ["Rank", "Name", "Category", "Messages", "Registered Messages", "Guest Messages", "Unique Users", "Favorites", "Popularity Score"];
    const rows = characters.map((c) => [
      c.popularity_rank,
      `"${c.name}"`,
      `"${c.category}"`,
      c.messages_count,
      c.registered_messages,
      c.guest_messages,
      c.unique_users,
      c.favorites_count,
      c.popularity_score,
    ]);
    const csvContent = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `character_engagement_analytics_${range}_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Header ───────────────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Companion Engagement Analytics
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              Leaderboard & Retention
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Character multi-factor engagement ranking, message shares, and user attachment scores.
          </p>
        </div>

        {/* Range Selector & Actions */}
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] gap-1">
            {RANGES.map((r) => {
              const isSelected = range === r.value;
              return (
                <button
                  key={r.value}
                  onClick={() => setRange(r.value)}
                  className={`relative flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    isSelected
                      ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                      : "text-[var(--muted)] hover:text-[var(--foreground)]"
                  }`}
                >
                  {isSelected && loading && (
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-ping" />
                  )}
                  {r.label}
                </button>
              );
            })}
          </div>

          <button
            onClick={exportCSV}
            disabled={loading || !characters.length}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-medium text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Export CSV"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Export CSV</span>
          </button>

          <button
            onClick={fetchCharData}
            disabled={loading}
            className="p-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--muted)] hover:text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all shadow-xs disabled:opacity-50"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-500" : ""}`} />
          </button>
        </div>
      </div>

      {/* ─── Top Shimmer Loading Progress Bar ─────────────────────────── */}
      {loading && (
        <div className="w-full h-1 bg-indigo-500/10 rounded-full overflow-hidden relative -mt-4">
          <div className="h-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-indigo-500 shimmer w-full" />
        </div>
      )}

      {/* ─── First-Time Loading Skeleton ─────────────────────────────── */}
      {loading && characters.length === 0 ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] h-24 animate-pulse" />
            ))}
          </div>
          <div className="h-96 rounded-2xl bg-[var(--surface-elevated)] border border-[var(--border)] animate-pulse" />
        </div>
      ) : (
        <div className={`space-y-6 transition-opacity duration-300 ${loading ? "opacity-75" : "opacity-100"}`}>
          {/* ─── Metric Cards ─────────────────────────────────────────── */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-medium text-[var(--muted)]">Active Characters</span>
                <Sparkles className="w-4 h-4 text-indigo-500" />
              </div>
              <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                {characters.length}
              </div>
              <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                Tracked in this period
              </span>
            </div>

            <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-medium text-[var(--muted)]">Total Messages</span>
                <MessageSquare className="w-4 h-4 text-blue-500" />
              </div>
              <div className="text-2xl font-bold text-blue-600 dark:text-blue-400 font-mono">
                {totalMessages.toLocaleString()}
              </div>
              <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                User & guest interaction volume
              </span>
            </div>

            <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-medium text-[var(--muted)]">Total Conversations</span>
                <Users className="w-4 h-4 text-purple-500" />
              </div>
              <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
                {totalConversations.toLocaleString()}
              </div>
              <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                Distinct user chat sessions
              </span>
            </div>

            <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-medium text-[var(--muted)]">Total Favorites</span>
                <Heart className="w-4 h-4 text-rose-500" />
              </div>
              <div className="text-2xl font-bold text-rose-600 dark:text-rose-400 font-mono">
                {totalFavorites.toLocaleString()}
              </div>
              <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
                User heart bookmarks
              </span>
            </div>
          </div>

          {/* ─── Search & Category Filter ─────────────────────────────── */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <form onSubmit={handleSearchSubmit} className="relative w-full sm:w-80">
              <Search className="w-4 h-4 text-[var(--muted-soft)] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search companions..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full pl-9 pr-3 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] placeholder:text-[var(--muted-soft)] text-xs focus:border-indigo-500 outline-none transition-all"
              />
            </form>

            <div className="flex items-center gap-2 w-full sm:w-auto">
              <Filter className="w-3.5 h-3.5 text-[var(--muted)] shrink-0" />
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full sm:w-auto px-3 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none"
              >
                <option value="">All Categories</option>
                <option value="General">General</option>
                <option value="Anime">Anime</option>
                <option value="Childhood Friend">Childhood Friend</option>
                <option value="Yandere">Yandere</option>
                <option value="Tsundere">Tsundere</option>
                <option value="Sci-Fi">Sci-Fi</option>
                <option value="Romance">Romance</option>
                <option value="Gaming">Gaming</option>
                <option value="Fantasy">Fantasy</option>
              </select>
            </div>
          </div>

          {/* ─── Error Alert ──────────────────────────────────────────── */}
          {error && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
              <button onClick={fetchCharData} className="underline font-semibold">Retry</button>
            </div>
          )}

          {/* ─── Full Leaderboard Table ───────────────────────────────── */}
          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] overflow-hidden shadow-xs">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--table-header-bg)] border-b border-[var(--border)] text-[var(--muted)] font-semibold uppercase text-[10px] tracking-wider">
                  <tr>
                    <th className="py-3 px-4">Rank</th>
                    <th className="py-3 px-4">Companion</th>
                    <th className="py-3 px-4">Category</th>
                    <th className="py-3 px-4 text-right">Messages</th>
                    <th className="py-3 px-4 text-right">Unique Users</th>
                    <th className="py-3 px-4 text-right">Favorites</th>
                    <th className="py-3 px-4 text-right">Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {characters.map((c) => {
                    const rankColor =
                      c.popularity_rank === 1
                        ? "bg-amber-500/10 text-amber-500 border-amber-500/20"
                        : c.popularity_rank === 2
                        ? "bg-slate-500/10 text-slate-400 border-slate-500/20"
                        : c.popularity_rank === 3
                        ? "bg-amber-700/10 text-amber-700 dark:text-amber-600 border-amber-700/20"
                        : "bg-[var(--surface-input)] text-[var(--muted)] border-[var(--border)]";

                    return (
                      <tr key={c.character_id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                        <td className="py-3 px-4">
                          <span className={`inline-flex items-center justify-center w-6 h-6 rounded-md text-xs font-bold border ${rankColor}`}>
                            {c.popularity_rank === 1 ? (
                              <Trophy className="w-3.5 h-3.5 text-amber-500" />
                            ) : (
                              c.popularity_rank
                            )}
                          </span>
                        </td>

                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2.5">
                            {c.avatar_url ? (
                              <img
                                src={c.avatar_url}
                                alt={c.name}
                                className="w-8 h-8 rounded-full object-cover border border-[var(--border)] shrink-0"
                              />
                            ) : (
                              <div className="w-8 h-8 rounded-full bg-indigo-500/10 text-indigo-500 flex items-center justify-center border border-indigo-500/20 font-bold text-xs shrink-0">
                                {c.name[0]}
                              </div>
                            )}
                            <div>
                              <p className="font-bold text-[var(--foreground)] truncate max-w-[180px]">{c.name}</p>
                              <p className="text-[10px] text-[var(--muted-soft)]">{c.category}</p>
                            </div>
                          </div>
                        </td>

                        <td className="py-3 px-4">
                          <span className="px-2 py-0.5 rounded-full text-[10px] bg-[var(--surface-input)] border border-[var(--border)] text-[var(--muted)]">
                            {c.category}
                          </span>
                        </td>

                        <td className="py-3 px-4 text-right font-mono font-bold text-[var(--foreground)]">
                          {c.messages_count.toLocaleString()}
                        </td>

                        <td className="py-3 px-4 text-right font-mono text-[var(--muted)]">
                          {c.unique_users.toLocaleString()}
                        </td>

                        <td className="py-3 px-4 text-right font-mono text-rose-500 font-medium">
                          ♥ {c.favorites_count.toLocaleString()}
                        </td>

                        <td className="py-3 px-4 text-right font-mono font-bold text-indigo-600 dark:text-indigo-400">
                          {c.popularity_score.toFixed(1)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
