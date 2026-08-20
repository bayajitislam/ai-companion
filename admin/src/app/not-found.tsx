import Link from "next/link";
import { FileQuestion, Home } from "lucide-react";

export default function NotFound() {
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center p-6 text-center">
      <div className="glass-panel p-8 rounded-2xl max-w-md w-full space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-indigo-500/15 text-indigo-400 mx-auto flex items-center justify-center border border-indigo-500/25">
          <FileQuestion className="w-6 h-6" />
        </div>
        <h2 className="text-lg font-semibold text-white">404 — Page Not Found</h2>
        <p className="text-xs text-zinc-400 leading-relaxed">
          The page or administrative resource you requested does not exist.
        </p>
        <Link
          href="/"
          className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 text-white text-sm font-semibold rounded-xl transition-all flex items-center justify-center gap-2 shadow-sm"
        >
          <Home className="w-4 h-4" />
          Back to Dashboard
        </Link>
      </div>
    </div>
  );
}
