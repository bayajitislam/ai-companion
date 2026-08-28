"use client";

import { CharacterAnalyticsItem } from "@/lib/api";
import { Sparkles, MessageSquare, Users, Heart, Trophy } from "lucide-react";
import Link from "next/link";

interface TopCharactersTableProps {
  characters: CharacterAnalyticsItem[];
}

export default function TopCharactersTable({ characters }: TopCharactersTableProps) {
  if (!characters || characters.length === 0) {
    return (
      <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
        <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">Top Characters</h4>
        <div className="h-48 flex items-center justify-center text-xs text-[var(--muted)]">
          No character engagement data recorded.
        </div>
      </div>
    );
  }

  return (
    <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs flex flex-col justify-between">
      {/* Header */}
      <div className="flex items-center justify-between gap-3 mb-4">
        <div>
          <h4 className="text-sm font-semibold text-[var(--foreground)] tracking-tight">
            Top Companion Leaderboard
          </h4>
          <p className="text-xs text-[var(--muted)] mt-0.5">
            Ranked by multi-factor engagement & user favorites
          </p>
        </div>
        <Link
          href="/characters"
          className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
        >
          View all →
        </Link>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-[var(--border)] text-[var(--muted)] font-medium">
              <th className="pb-2.5 pl-1">Rank</th>
              <th className="pb-2.5">Character</th>
              <th className="pb-2.5">Category</th>
              <th className="pb-2.5 text-right">Messages</th>
              <th className="pb-2.5 text-right">Unique Users</th>
              <th className="pb-2.5 text-right">Favorites</th>
              <th className="pb-2.5 text-right pr-1">Score</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-subtle)]">
            {characters.slice(0, 5).map((char) => {
              const rankColor =
                char.popularity_rank === 1
                  ? "bg-amber-500/10 text-amber-500 border-amber-500/20"
                  : char.popularity_rank === 2
                  ? "bg-slate-500/10 text-slate-400 border-slate-500/20"
                  : char.popularity_rank === 3
                  ? "bg-amber-700/10 text-amber-700 dark:text-amber-600 border-amber-700/20"
                  : "bg-[var(--surface-input)] text-[var(--muted)] border-[var(--border)]";

              return (
                <tr key={char.character_id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                  {/* Rank */}
                  <td className="py-2.5 pl-1">
                    <span className={`inline-flex items-center justify-center w-5 h-5 rounded-md text-[10px] font-bold border ${rankColor}`}>
                      {char.popularity_rank === 1 ? (
                        <Trophy className="w-3 h-3 text-amber-500" />
                      ) : (
                        char.popularity_rank
                      )}
                    </span>
                  </td>

                  {/* Character Name & Avatar */}
                  <td className="py-2.5">
                    <div className="flex items-center gap-2.5">
                      {char.avatar_url ? (
                        <img
                          src={char.avatar_url}
                          alt={char.name}
                          className="w-7 h-7 rounded-full object-cover border border-[var(--border)]"
                        />
                      ) : (
                        <div className="w-7 h-7 rounded-full bg-indigo-500/10 text-indigo-500 flex items-center justify-center border border-indigo-500/20 font-bold text-xs">
                          {char.name[0]}
                        </div>
                      )}
                      <div>
                        <div className="font-medium text-[var(--foreground)] truncate max-w-[140px]">
                          {char.name}
                        </div>
                      </div>
                    </div>
                  </td>

                  {/* Category */}
                  <td className="py-2.5">
                    <span className="px-2 py-0.5 rounded-full text-[10px] bg-[var(--surface-input)] border border-[var(--border)] text-[var(--muted)]">
                      {char.category}
                    </span>
                  </td>

                  {/* Messages */}
                  <td className="py-2.5 text-right font-mono font-medium text-[var(--foreground)]">
                    {char.messages_count.toLocaleString()}
                  </td>

                  {/* Users */}
                  <td className="py-2.5 text-right font-mono text-[var(--muted)]">
                    {char.unique_users.toLocaleString()}
                  </td>

                  {/* Favorites */}
                  <td className="py-2.5 text-right font-mono text-rose-500">
                    {char.favorites_count.toLocaleString()}
                  </td>

                  {/* Score */}
                  <td className="py-2.5 text-right pr-1 font-mono font-bold text-indigo-600 dark:text-indigo-400">
                    {char.popularity_score.toFixed(1)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
