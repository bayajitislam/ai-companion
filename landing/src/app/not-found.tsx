import Link from "next/link";
import { ArrowLeft, MessageSquareHeart } from "lucide-react";

export default function NotFound() {
  return (
    <main className="min-h-screen bg-[#07070D] text-white flex items-center justify-center p-6 text-center">
      <div className="max-w-md space-y-6">
        <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-primary to-accent-violet flex items-center justify-center text-white mx-auto shadow-lg shadow-primary/20">
          <MessageSquareHeart className="w-6 h-6" />
        </div>

        <div className="space-y-2">
          <h1 className="font-display text-4xl font-extrabold text-white">404</h1>
          <h2 className="font-display text-xl font-bold text-muted">Page Not Found</h2>
          <p className="text-xs text-muted-soft">
            The page you are looking for does not exist or has moved.
          </p>
        </div>

        <div>
          <Link
            href="/"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-surface-card hover:bg-surface-elevated border border-white/10 text-xs font-semibold text-white transition-all shadow-xs"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Return to Home</span>
          </Link>
        </div>
      </div>
    </main>
  );
}
