"use client";

import { CheckCircle2, AlertCircle, X } from "lucide-react";

interface ToastProps {
  message: string | null;
  type?: "success" | "error";
  onClose: () => void;
}

export default function Toast({ message, type = "success", onClose }: ToastProps) {
  if (!message) return null;

  return (
    <div className="fixed bottom-6 right-6 z-50 flex items-center gap-3 px-4 py-3 rounded-2xl glass-panel shadow-2xl border transition-all animate-in slide-in-from-bottom-5">
      {type === "success" ? (
        <CheckCircle2 className="w-5 h-5 text-emerald-400" />
      ) : (
        <AlertCircle className="w-5 h-5 text-rose-400" />
      )}
      <span className="text-sm font-semibold text-slate-200">{message}</span>
      <button onClick={onClose} className="text-slate-400 hover:text-white transition-colors ml-2">
        <X className="w-4 h-4" />
      </button>
    </div>
  );
}
