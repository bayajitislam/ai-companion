import React from "react";
import { cn } from "@/lib/utils";
import { Loader2 } from "lucide-react";

interface LoadingStateProps {
  message?: string;
  className?: string;
}

/**
 * Standard loading state shown while async data is being fetched.
 */
export function LoadingState({
  message = "Loading...",
  className,
}: LoadingStateProps) {
  return (
    <div
      role="status"
      aria-label={message}
      className={cn(
        "flex flex-col items-center justify-center gap-3 py-16 text-zinc-500",
        className
      )}
    >
      <Loader2 className="w-5 h-5 animate-spin text-indigo-500" />
      <span className="text-xs">{message}</span>
    </div>
  );
}

/**
 * Skeleton row for table loading states.
 */
export function SkeletonRow({ cols = 5 }: { cols?: number }) {
  return (
    <tr>
      {Array.from({ length: cols }).map((_, i) => (
        <td key={i} className="px-4 py-3">
          <div className="h-4 rounded-lg bg-zinc-800 animate-pulse" style={{ width: `${60 + (i % 3) * 20}%` }} />
        </td>
      ))}
    </tr>
  );
}
