import React from "react";
import { cn } from "@/lib/utils";
import { InboxIcon } from "lucide-react";

interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
  className?: string;
}

/**
 * Standard empty state displayed when a list/table has no data.
 */
export function EmptyState({
  icon,
  title,
  description,
  action,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center py-16 px-6",
        className
      )}
    >
      <div className="w-12 h-12 rounded-2xl bg-zinc-800 border border-[var(--border)] flex items-center justify-center text-zinc-500 mb-4">
        {icon ?? <InboxIcon className="w-5 h-5" />}
      </div>
      <p className="text-sm font-semibold text-white mb-1">{title}</p>
      {description && (
        <p className="text-xs text-zinc-400 max-w-xs leading-relaxed mb-4">
          {description}
        </p>
      )}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}
