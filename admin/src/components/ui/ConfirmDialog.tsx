"use client";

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
  if (!isOpen) return null;

  const getVariantStyles = () => {
    switch (variant) {
      case "danger":
        return {
          icon: <AlertTriangle className="w-6 h-6 text-rose-500" />,
          buttonBg: "bg-rose-600 hover:bg-rose-500 shadow-rose-600/30 text-white",
          iconBg: "bg-rose-500/15 border-rose-500/30",
        };
      case "warning":
        return {
          icon: <AlertCircle className="w-6 h-6 text-amber-500" />,
          buttonBg: "bg-amber-600 hover:bg-amber-500 shadow-amber-600/30 text-white",
          iconBg: "bg-amber-500/15 border-amber-500/30",
        };
      default:
        return {
          icon: <Info className="w-6 h-6 text-indigo-500" />,
          buttonBg: "bg-indigo-600 hover:bg-indigo-500 shadow-indigo-600/30 text-white",
          iconBg: "bg-indigo-500/15 border-indigo-500/30",
        };
    }
  };

  const style = getVariantStyles();

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md transition-all duration-300 animate-in fade-in">
      <div className="glass-panel p-6 rounded-3xl border-slate-700/80 w-full max-w-md space-y-6 shadow-2xl relative overflow-hidden">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute right-4 top-4 text-slate-400 hover:text-white transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        {/* Content */}
        <div className="flex items-start gap-4">
          <div className={`p-3 rounded-2xl border ${style.iconBg} flex-shrink-0`}>
            {style.icon}
          </div>
          <div className="space-y-1 pr-4">
            <h3 className="text-lg font-bold text-white dark:text-white leading-tight">{title}</h3>
            <p className="text-xs text-slate-400 dark:text-slate-400 leading-relaxed">{description}</p>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            onClick={onClose}
            disabled={loading}
            className="px-4 py-2.5 rounded-xl text-xs font-semibold text-slate-300 hover:bg-slate-800/80 border border-slate-700 transition-colors"
          >
            {cancelText}
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className={`px-5 py-2.5 rounded-xl text-xs font-semibold shadow-lg transition-all ${style.buttonBg} disabled:opacity-50`}
          >
            {loading ? "Processing..." : confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}
