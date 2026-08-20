import { cn } from "@/lib/utils";

type BadgeVariant =
  | "default"
  | "primary"
  | "success"
  | "warning"
  | "destructive"
  | "info"
  | "premium"
  | "admin"
  | "muted"
  | "pending"
  | "resolved"
  | "dismissed"
  | "reviewed";

interface BadgeProps {
  variant?: BadgeVariant;
  children: React.ReactNode;
  className?: string;
  dot?: boolean;
}

const variantStyles: Record<BadgeVariant, string> = {
  default:     "bg-zinc-800 text-zinc-300 border-zinc-700",
  primary:     "bg-indigo-500/15 text-indigo-400 border-indigo-500/30",
  success:     "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  warning:     "bg-amber-500/15 text-amber-400 border-amber-500/30",
  destructive: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  info:        "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
  premium:     "bg-amber-500/15 text-amber-300 border-amber-400/30",
  admin:       "bg-indigo-500/15 text-indigo-300 border-indigo-400/30",
  muted:       "bg-zinc-800/60 text-zinc-500 border-zinc-700/50",
  pending:     "bg-amber-500/15 text-amber-400 border-amber-500/30",
  resolved:    "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  dismissed:   "bg-zinc-800/60 text-zinc-500 border-zinc-700/50",
  reviewed:    "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
};

const dotStyles: Record<BadgeVariant, string> = {
  default:     "bg-zinc-400",
  primary:     "bg-indigo-400",
  success:     "bg-emerald-400",
  warning:     "bg-amber-400",
  destructive: "bg-rose-400",
  info:        "bg-cyan-400",
  premium:     "bg-amber-400",
  admin:       "bg-indigo-400",
  muted:       "bg-zinc-500",
  pending:     "bg-amber-400",
  resolved:    "bg-emerald-400",
  dismissed:   "bg-zinc-500",
  reviewed:    "bg-cyan-400",
};

export function Badge({
  variant = "default",
  children,
  className,
  dot = false,
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wide border whitespace-nowrap",
        variantStyles[variant],
        className
      )}
    >
      {dot && (
        <span className={cn("w-1.5 h-1.5 rounded-full flex-shrink-0", dotStyles[variant])} />
      )}
      {children}
    </span>
  );
}
