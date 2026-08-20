import React from "react";
import { cn } from "@/lib/utils";

interface PageHeaderProps {
  title: string;
  description?: string;
  eyebrow?: string;
  icon?: React.ReactNode;
  actions?: React.ReactNode;
  className?: string;
}

/**
 * Standard page-level header used at the top of every admin page.
 *
 * Layout:
 * ┌─────────────────────────────────────────────────────┐
 * │ [eyebrow label]                                     │
 * │ [icon] Page Title                    [actions area] │
 * │ Description text                                    │
 * └─────────────────────────────────────────────────────┘
 */
export function PageHeader({
  title,
  description,
  eyebrow,
  icon,
  actions,
  className,
}: PageHeaderProps) {
  return (
    <div
      className={cn(
        "flex flex-col sm:flex-row sm:items-start justify-between gap-4 pb-5 border-b border-[var(--border-subtle)]",
        className
      )}
    >
      {/* Left: title + description */}
      <div className="min-w-0">
        {eyebrow && (
          <p className="flex items-center gap-1.5 text-[11px] font-semibold text-indigo-400 uppercase tracking-widest mb-1.5">
            {eyebrow}
          </p>
        )}

        <h1
          className={cn(
            "text-xl font-bold text-white tracking-tight leading-tight",
            icon && "flex items-center gap-2.5"
          )}
        >
          {icon && (
            <span className="text-zinc-400 flex-shrink-0">{icon}</span>
          )}
          {title}
        </h1>

        {description && (
          <p className="text-xs text-zinc-400 mt-1.5 leading-relaxed max-w-2xl">
            {description}
          </p>
        )}
      </div>

      {/* Right: action buttons */}
      {actions && (
        <div className="flex items-center gap-2 flex-shrink-0 self-start">
          {actions}
        </div>
      )}
    </div>
  );
}
