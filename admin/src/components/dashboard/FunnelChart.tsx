"use client";

import { GuestFunnelStageItem } from "@/lib/api";
import { UserCheck, MessageSquare, Shield, UserPlus, Zap, Crown } from "lucide-react";

interface FunnelChartProps {
  stages: GuestFunnelStageItem[];
  overallConversionRate: number;
}

const stageIcons: Record<string, any> = {
  guest_session: UserCheck,
  chat_started: MessageSquare,
  gate_shown: Shield,
  signup: UserPlus,
  active_user: Zap,
  vip_converted: Crown,
};

export default function FunnelChart({ stages, overallConversionRate }: FunnelChartProps) {
  if (!stages || stages.length === 0) {
    return (
      <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
        <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">Guest Conversion Funnel</h4>
        <div className="h-48 flex items-center justify-center text-xs text-[var(--muted)]">
          No guest funnel events recorded for this period.
        </div>
      </div>
    );
  }

  const maxCount = Math.max(...stages.map((s) => s.count), 1);

  return (
    <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs flex flex-col justify-between">
      {/* Header */}
      <div className="flex items-center justify-between gap-3 mb-5">
        <div>
          <h4 className="text-sm font-semibold text-[var(--foreground)] tracking-tight">
            Guest Conversion Funnel
          </h4>
          <p className="text-xs text-[var(--muted)] mt-0.5">
            Stage-by-stage acquisition & monetization pipeline
          </p>
        </div>
        <div className="text-right">
          <span className="text-xs text-[var(--muted)] block">Overall Conversion</span>
          <span className="text-base font-bold text-emerald-600 dark:text-emerald-400 font-mono">
            {overallConversionRate.toFixed(1)}%
          </span>
        </div>
      </div>

      {/* Pipeline Stage Rows */}
      <div className="space-y-3">
        {stages.map((stage, idx) => {
          const Icon = stageIcons[stage.stage_key] || UserCheck;
          const barWidth = stage.count > 0 ? Math.max(8, (stage.count / maxCount) * 100) : 0;

          return (
            <div key={stage.stage_key} className="relative group">
              <div className="flex items-center justify-between text-xs mb-1">
                <div className="flex items-center gap-2 font-medium text-[var(--foreground)]">
                  <div className="w-5 h-5 rounded-md bg-indigo-500/10 text-indigo-500 flex items-center justify-center flex-shrink-0">
                    <Icon className="w-3 h-3" />
                  </div>
                  <span>{stage.stage_name}</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-bold font-mono text-[var(--foreground)]">
                    {stage.count.toLocaleString()}
                  </span>
                  {idx > 0 && (
                    <span className="text-[11px] font-mono text-[var(--muted)]">
                      ({stage.conversion_from_previous_pct.toFixed(1)}%)
                    </span>
                  )}
                </div>
              </div>

              {/* Progress bar */}
              <div className="h-2.5 w-full rounded-full bg-[var(--surface-input)] overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-indigo-600 to-indigo-400 transition-all duration-500"
                  style={{ width: `${barWidth}%` }}
                />
              </div>

              {/* Drop-off hint */}
              {stage.drop_off_count > 0 && idx < stages.length - 1 && (
                <div className="text-[10px] text-rose-500/80 font-mono mt-0.5 flex items-center gap-1 pl-7">
                  <span>↓ {stage.drop_off_count.toLocaleString()} dropped off</span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
