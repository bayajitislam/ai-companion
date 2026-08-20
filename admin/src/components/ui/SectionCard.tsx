import React from "react";
import { cn } from "@/lib/utils";

interface SectionCardProps {
  /** Icon shown in the left of the card header */
  icon?: React.ReactNode;
  /** Card section title */
  title?: string;
  /** Subtitle / description below the title */
  description?: string;
  /** Badge or status pill shown right of the title */
  badge?: React.ReactNode;
  /** Action buttons shown in the top-right of the card header */
  actions?: React.ReactNode;
  /** Whether to render a divider between header and body */
  divider?: boolean;
  children: React.ReactNode;
  className?: string;
  /** Icon container color theme */
  iconVariant?: "default" | "primary" | "success" | "warning" | "destructive" | "info";
}

const iconVariantStyles = {
  default:     "bg-zinc-800 text-zinc-300 border-zinc-700",
  primary:     "bg-indigo-500/15 text-indigo-400 border-indigo-500/25",
  success:     "bg-emerald-500/15 text-emerald-400 border-emerald-500/25",
  warning:     "bg-amber-500/15 text-amber-400 border-amber-500/25",
  destructive: "bg-rose-500/15 text-rose-400 border-rose-500/25",
  info:        "bg-cyan-500/15 text-cyan-400 border-cyan-500/25",
};

/**
 * Standardized section card / panel.
 * Used for each logical section within an admin page.
 */
export function SectionCard({
  icon,
  title,
  description,
  badge,
  actions,
  divider = true,
  children,
  className,
  iconVariant = "default",
}: SectionCardProps) {
  const hasHeader = icon || title || description || badge || actions;

  return (
    <div
      className={cn(
        "rounded-2xl border border-[var(--border)] bg-[var(--surface)] shadow-sm overflow-hidden",
        className
      )}
    >
      {hasHeader && (
        <div
          className={cn(
            "px-5 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3",
            divider && "border-b border-[var(--border)]"
          )}
        >
          {/* Left: icon + text */}
          <div className="flex items-start gap-3 min-w-0">
            {icon && (
              <div
                className={cn(
                  "p-2 rounded-xl border flex-shrink-0 flex items-center justify-center",
                  iconVariantStyles[iconVariant]
                )}
              >
                {icon}
              </div>
            )}
            {(title || description || badge) && (
              <div className="min-w-0">
                {title && (
                  <div className="flex items-center gap-2 flex-wrap">
                    <h2 className="text-sm font-semibold text-white leading-snug">
                      {title}
                    </h2>
                    {badge}
                  </div>
                )}
                {description && (
                  <p className="text-xs text-zinc-400 mt-0.5 leading-relaxed">
                    {description}
                  </p>
                )}
              </div>
            )}
          </div>

          {/* Right: actions */}
          {actions && (
            <div className="flex items-center gap-2 flex-shrink-0 self-start sm:self-auto">
              {actions}
            </div>
          )}
        </div>
      )}

      {/* Body */}
      <div className="p-5">{children}</div>
    </div>
  );
}
