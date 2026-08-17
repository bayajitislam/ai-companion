import Link from "next/link";
import { FileQuestion, Home } from "lucide-react";

export default function NotFound() {
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center p-6 text-center">
      <div className="glass-panel p-8 rounded-3xl border-slate-800 max-w-md w-full space-y-4">
        <div className="w-14 h-14 rounded-2xl bg-indigo-500/20 text-indigo-400 mx-auto flex items-center justify-center border border-indigo-500/30">
          <FileQuestion className="w-8 h-8" />
        </div>
        <h2 className="text-xl font-bold text-white">404 — Page Not Found</h2>
        <p className="text-xs text-slate-400">
          The page or administrative resource you requested does not exist.
        </p>
        <Link
          href="/"
          className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold rounded-xl transition-all flex items-center justify-center gap-2"
        >
          <Home className="w-4 h-4" />
          Back to Dashboard Overview
        </Link>
      </div>
    </div>
  );
}
