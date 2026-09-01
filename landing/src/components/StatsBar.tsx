"use client";

import { MessageSquare, Star, Zap, ShieldCheck } from "lucide-react";

const STATS = [
  {
    icon: MessageSquare,
    value: "100,000+",
    label: "Daily Conversations",
    color: "text-primary",
    bg: "bg-primary/10",
    border: "border-primary/20",
  },
  {
    icon: Star,
    value: "4.9 / 5.0",
    label: "User Community Rating",
    color: "text-amber-400",
    bg: "bg-amber-400/10",
    border: "border-amber-400/20",
  },
  {
    icon: Zap,
    value: "< 1.2s",
    label: "Ultra-Fast AI Streaming",
    color: "text-cyan-400",
    bg: "bg-cyan-400/10",
    border: "border-cyan-400/20",
  },
  {
    icon: ShieldCheck,
    value: "100% Private",
    label: "End-to-End Encrypted",
    color: "text-emerald-400",
    bg: "bg-emerald-400/10",
    border: "border-emerald-400/20",
  },
];

export default function StatsBar() {
  return (
    <section className="relative py-10 bg-surface-card/60 border-y border-white/5 backdrop-blur-xl">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 lg:gap-8">
          {STATS.map((stat, i) => {
            const IconComponent = stat.icon;
            return (
              <div
                key={i}
                className="flex items-center gap-4 p-4 rounded-2xl bg-surface-elevated/40 border border-white/5 hover:border-white/10 transition-all group"
              >
                <div
                  className={`p-3 rounded-xl ${stat.bg} ${stat.color} border ${stat.border} flex-shrink-0 group-hover:scale-110 transition-transform`}
                >
                  <IconComponent className="w-5 h-5" />
                </div>
                <div>
                  <div className="text-lg sm:text-xl font-extrabold text-white font-display tracking-tight">
                    {stat.value}
                  </div>
                  <div className="text-xs text-muted font-medium">
                    {stat.label}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
