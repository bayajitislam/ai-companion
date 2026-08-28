import Link from "next/link";
import { LucideIcon, TrendingUp, TrendingDown, Minus, ArrowUpRight } from "lucide-react";
import { DashboardKPIItem } from "@/lib/api";

interface KPICardProps {
  kpi: DashboardKPIItem;
  icon: LucideIcon;
  iconColor?: string;
  subtext?: string;
  href?: string;
  onClick?: () => void;
}

export default function KPICard({
  kpi,
  icon: Icon,
  iconColor = "text-indigo-500",
  subtext,
  href,
  onClick,
}: KPICardProps) {
  const isUp = kpi.trend_direction === "up";
  const isDown = kpi.trend_direction === "down";

  const badgeBg = isUp
    ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
    : isDown
    ? "bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20"
    : "bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 border-zinc-500/20";

  const TrendIcon = isUp ? TrendingUp : isDown ? TrendingDown : Minus;

  const content = (
    <div className={`p-4 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs hover:border-[var(--border-hover)] transition-all flex flex-col justify-between group ${href ? "cursor-pointer" : ""}`}>
      {/* Top row: Label & Icon */}
      <div className="flex items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="text-xs font-medium text-[var(--muted)] truncate">
            {kpi.label}
          </span>
          {href && (
            <ArrowUpRight className="w-3 h-3 text-[var(--muted-soft)] opacity-0 group-hover:opacity-100 transition-opacity" />
          )}
        </div>
        <div className={`w-8 h-8 rounded-lg bg-[var(--surface-input)] border border-[var(--border-subtle)] flex items-center justify-center ${iconColor} flex-shrink-0`}>
          <Icon className="w-4 h-4" />
        </div>
      </div>

      {/* Middle row: Big metric value */}
      <div className="flex items-baseline gap-2 mb-2">
        <h3 className="text-2xl font-bold text-[var(--foreground)] tracking-tight">
          {kpi.formatted_value}
        </h3>
        {kpi.unit && kpi.unit !== "$" && kpi.unit !== "%" && (
          <span className="text-xs font-normal text-[var(--muted-soft)]">
            {kpi.unit}
          </span>
        )}
      </div>

      {/* Bottom row: Delta badge & subtext */}
      <div className="flex items-center gap-2 pt-2 border-t border-[var(--border-subtle)]">
        <span className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[11px] font-semibold border ${badgeBg}`}>
          <TrendIcon className="w-3 h-3" />
          {kpi.formatted_change}
        </span>
        <span className="text-[11px] text-[var(--muted-soft)] truncate">
          {subtext || "vs previous period"}
        </span>
      </div>
    </div>
  );

  if (href) {
    return (
      <Link href={href} className="block">
        {content}
      </Link>
    );
  }

  return content;
}

