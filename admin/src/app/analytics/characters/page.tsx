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
              Character & Companion Analytics
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20 font-mono">
              Engagement Matrix
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Companion chat volumes, user favorites, unique chatters, and multi-factor popularity rankings.
          </p>
        </div>

        {/* Range Selector & Actions */}
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] gap-1">
            {RANGES.map((r) => (
              <button
                key={r.value}
                onClick={() => setRange(r.value)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  range === r.value
                    ? "bg-[var(--surface-elevated)] text-[var(--foreground)] font-semibold shadow-xs border border-[var(--border)]"
                    : "text-[var(--muted)] hover:text-[var(--foreground)]"
                }`}
              >
                {r.label}
              </button>
            ))}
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

      {/* ─── Metric Cards ─────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-[var(--muted)]">Active Companions</span>
            <Sparkles className="w-4 h-4 text-purple-500" />
          </div>
          <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
            {characters.length}
          </div>
          <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
            Indexed waifu characters
          </span>
        </div>

        <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-[var(--muted)]">Total Messages</span>
            <MessageSquare className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-bold text-indigo-600 dark:text-indigo-400 font-mono">
            {totalMessages.toLocaleString()}
          </div>
          <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
            Registered & guest messages
          </span>
        </div>

        <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-medium text-[var(--muted)]">Conversations</span>
            <Users className="w-4 h-4 text-blue-500" />
          </div>
          <div className="text-2xl font-bold text-[var(--foreground)] font-mono">
            {totalConversations.toLocaleString()}
          </div>
          <span className="text-[11px] text-[var(--muted-soft)] mt-1 block">
            Unique chat threads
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
            Bookmarked by active users
          </span>
        </div>
      </div>

      {/* ─── Search & Category Filter ──────────────────────────────────── */}
      <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs flex flex-col md:flex-row items-center justify-between gap-3">
        <form onSubmit={handleSearchSubmit} className="relative flex-1 w-full">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--muted-soft)]" />
          <input
            type="text"
            placeholder="Search characters by name or title..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] placeholder-[var(--muted-soft)] focus:outline-none focus:border-indigo-500 transition-all"
          />
        </form>

        <div className="flex items-center gap-2 w-full md:w-auto">
          <Filter className="w-3.5 h-3.5 text-[var(--muted)]" />
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-3 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] focus:outline-none w-full md:w-auto"
          >
            <option value="">All Categories</option>
            <option value="Anime">Anime</option>
            <option value="General">General</option>
            <option value="Tsundere">Tsundere</option>
            <option value="Yandere">Yandere</option>
            <option value="Sci-Fi">Sci-Fi</option>
            <option value="Romance">Romance</option>
            <option value="Fantasy">Fantasy</option>
          </select>
        </div>
      </div>

      {/* ─── Error Alert ──────────────────────────────────────────────── */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
          <button onClick={fetchCharData} className="underline font-semibold">Retry</button>
        </div>
      )}

      {/* ─── Distribution Breakdown & Leaderboard Table ────────────────── */}
      <div className="space-y-6">
        {/* Character Distribution Share Bars */}
        {distribution && distribution.length > 0 && (
          <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">Message Share Distribution</h4>
            <p className="text-xs text-[var(--muted)] mb-4">Percentage of total user messages per character</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {distribution.slice(0, 8).map((d) => (
                <div key={d.character_id} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium">
                    <span className="text-[var(--foreground)] font-medium truncate max-w-[180px]">{d.character_name}</span>
                    <span className="font-mono text-[var(--muted)]">
                      {d.message_count.toLocaleString()} ({d.percentage.toFixed(1)}%)
                    </span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-[var(--surface-input)] overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-purple-600 to-indigo-500"
                      style={{ width: `${Math.min(100, Math.max(4, d.percentage))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Detailed Leaderboard Table */}
        <div className="rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--table-header-bg)] text-[var(--muted)] font-medium">
                  <th className="py-3 px-4">Rank</th>
                  <th className="py-3 px-4">Character</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4 text-right">Messages</th>
                  <th className="py-3 px-4 text-right">Reg / Guest</th>
                  <th className="py-3 px-4 text-right">Unique Users</th>
                  <th className="py-3 px-4 text-right">Favorites</th>
                  <th className="py-3 px-4 text-right pr-4">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {loading && characters.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-12 text-center text-[var(--muted)]">
                      <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-indigo-500" />
                      Loading character analytics...
                    </td>
                  </tr>
                ) : characters.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-12 text-center text-[var(--muted)]">
                      No character metrics found.
                    </td>
                  </tr>
                ) : (
                  characters.map((char) => {
                    const rankBadge =
                      char.popularity_rank === 1
                        ? "bg-amber-500/10 text-amber-500 border-amber-500/20"
                        : char.popularity_rank === 2
                        ? "bg-slate-500/10 text-slate-400 border-slate-500/20"
                        : char.popularity_rank === 3
                        ? "bg-amber-700/10 text-amber-700 dark:text-amber-600 border-amber-700/20"
                        : "bg-[var(--surface-input)] text-[var(--muted)] border-[var(--border)]";

                    return (
                      <tr key={char.character_id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                        <td className="py-3 px-4">
                          <span className={`inline-flex items-center justify-center w-6 h-6 rounded-md text-xs font-bold border ${rankBadge}`}>
                            {char.popularity_rank === 1 ? (
                              <Trophy className="w-3.5 h-3.5 text-amber-500" />
                            ) : (
                              char.popularity_rank
                            )}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2.5">
                            {char.avatar_url ? (
                              <img
                                src={char.avatar_url}
                                alt={char.name}
                                className="w-8 h-8 rounded-full object-cover border border-[var(--border)]"
                              />
                            ) : (
                              <div className="w-8 h-8 rounded-full bg-indigo-500/10 text-indigo-500 flex items-center justify-center border border-indigo-500/20 font-bold text-xs">
                                {char.name[0]}
                              </div>
                            )}
                            <div>
                              <div className="font-semibold text-[var(--foreground)]">{char.name}</div>
                              {char.is_featured && (
                                <span className="text-[9px] px-1 py-0.2 rounded bg-amber-500/10 text-amber-500 font-semibold border border-amber-500/20">
                                  FEATURED
                                </span>
                              )}
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <span className="px-2 py-0.5 rounded-full text-[10px] bg-[var(--surface-input)] border border-[var(--border)] text-[var(--muted)]">
                            {char.category}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-right font-mono font-bold text-[var(--foreground)]">
                          {char.messages_count.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-[var(--muted)]">
                          {char.registered_messages.toLocaleString()} / {char.guest_messages.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-[var(--foreground)]">
                          {char.unique_users.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-rose-500 font-medium">
                          {char.favorites_count.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right pr-4 font-mono font-bold text-indigo-600 dark:text-indigo-400">
                          {char.popularity_score.toFixed(1)}
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
