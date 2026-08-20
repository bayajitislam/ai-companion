"use client";

import { useEffect, useRef } from "react";
import { AlertTriangle, AlertCircle, Info, X } from "lucide-react";

interface ConfirmDialogProps {
  isOpen: boolean;
  title: string;
  description: string;
  confirmText?: string;
  cancelText?: string;
  variant?: "danger" | "warning" | "info";
  loading?: boolean;
  onConfirm: () => void;
  onClose: () => void;
}

export default function ConfirmDialog({
  isOpen,
  title,
  description,
  confirmText = "Confirm",
  cancelText = "Cancel",
  variant = "danger",
  loading = false,
  onConfirm,
  onClose,
}: ConfirmDialogProps) {
  const titleId = "confirm-dialog-title";
  const descId  = "confirm-dialog-desc";

  // Close on Escape key
  useEffect(() => {
    if (!isOpen) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handler);
    return () => document.removeEventListener("keydown", handler);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const getVariantStyles = () => {
    switch (variant) {
      case "danger":
        return {
          icon:     <AlertTriangle className="w-5 h-5 text-rose-400" />,
          iconBg:   "bg-rose-500/15 border-rose-500/25 text-rose-400",
          confirm:  "bg-rose-600 hover:bg-rose-500 active:bg-rose-700 text-white border border-rose-500/30 shadow-sm",
        };
      case "warning":
        return {
          icon:     <AlertCircle className="w-5 h-5 text-amber-400" />,
          iconBg:   "bg-amber-500/15 border-amber-500/25 text-amber-400",
          confirm:  "bg-amber-600 hover:bg-amber-500 active:bg-amber-700 text-white border border-amber-400/30 shadow-sm",
        };
      default:
        return {
          icon:     <Info className="w-5 h-5 text-indigo-400" />,
          iconBg:   "bg-indigo-500/15 border-indigo-500/25 text-indigo-400",
          confirm:  "bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 text-white border border-indigo-400/30 shadow-sm",
        };
    }
  };

  const style = getVariantStyles();

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      aria-describedby={descId}
    >
      <div className="bg-[var(--surface)] border border-[var(--border)] rounded-2xl w-full max-w-md shadow-dialog p-6 space-y-5 relative animate-in">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute right-4 top-4 text-zinc-500 hover:text-zinc-200 transition-colors rounded-lg p-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
          aria-label="Close dialog"
        >
          <X className="w-4 h-4" />
        </button>

        {/* Icon + Title + Description */}
        <div className="flex items-start gap-4 pr-6">
          <div className={`p-2.5 rounded-xl border flex-shrink-0 ${style.iconBg}`}>
            {style.icon}
          </div>
          <div className="space-y-1 min-w-0">
            <h3
              id={titleId}
              className="text-base font-semibold text-white leading-snug"
            >
              {title}
            </h3>
            <p
              id={descId}
              className="text-xs text-zinc-400 leading-relaxed"
            >
              {description}
            </p>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-2.5 pt-1">
          <button
            onClick={onClose}
            disabled={loading}
            className="px-4 py-2 rounded-xl text-xs font-semibold text-zinc-300 hover:text-white hover:bg-zinc-800 border border-zinc-700 hover:border-zinc-600 transition-all disabled:opacity-50"
          >
            {cancelText}
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className={`px-5 py-2 rounded-xl text-xs font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed ${style.confirm}`}
          >
            {loading ? "Processing..." : confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}
