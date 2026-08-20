"use client";

import { useEffect } from "react";
import { CheckCircle2, AlertCircle, X } from "lucide-react";

interface ToastProps {
  message: string | null;
  type?: "success" | "error";
  onClose: () => void;
  /** Auto-dismiss after this many ms. Defaults to 4000. Set 0 to disable. */
  duration?: number;
}

export default function Toast({
  message,
  type = "success",
  onClose,
  duration = 4000,
}: ToastProps) {
  // Auto-dismiss
  useEffect(() => {
    if (!message || duration === 0) return;
    const t = setTimeout(onClose, duration);
    return () => clearTimeout(t);
  }, [message, duration, onClose]);

  if (!message) return null;

  const isSuccess = type === "success";

  return (
    <div
      role="status"
      aria-live="polite"
      aria-atomic="true"
      className="fixed bottom-6 right-6 z-50 flex items-center gap-3 px-4 py-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border-hover)] shadow-dialog max-w-sm slide-in-bottom"
    >
      {isSuccess ? (
        <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
      ) : (
        <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
      )}
      <span className="text-xs font-medium text-zinc-200 flex-1 min-w-0 leading-relaxed">
        {message}
      </span>
      <button
        onClick={onClose}
        aria-label="Dismiss notification"
        className="text-zinc-500 hover:text-zinc-200 transition-colors flex-shrink-0 p-0.5 rounded"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}
