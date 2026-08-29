import { ArrowRight, Sparkles, MessageSquare } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function FinalCta() {
  return (
    <section className="py-24 relative bg-[#07070D] border-t border-white/5 overflow-hidden">
      {/* Glow highlight */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[400px] bg-gradient-to-r from-primary/20 via-accent-violet/15 to-accent-cyan/15 rounded-full blur-[150px] pointer-events-none -z-10" />

      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="relative rounded-[36px] bg-gradient-to-b from-[#181329] to-[#0D0B17] border border-white/15 p-10 sm:p-16 text-center space-y-8 shadow-2xl shadow-black/80 backdrop-blur-2xl">
          
          <div className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Ready When You Are</span>
          </div>

          <div className="space-y-4 max-w-2xl mx-auto">
            <h2 className="font-display text-3xl sm:text-5xl font-black text-white tracking-tight leading-tight">
              Someone is waiting to <br className="hidden sm:inline" />
              hear from you.
            </h2>
            <p className="text-base sm:text-lg text-muted leading-relaxed">
              Your next heartfelt conversation starts in seconds. Connect with your favorite anime companion today.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
            <a
              href={APP_CONFIG.playStoreUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="w-full sm:w-auto px-9 py-4 rounded-full font-bold text-white bg-gradient-to-r from-primary via-primary-hover to-accent-violet shadow-xl shadow-primary/30 hover:shadow-primary/50 hover:scale-105 active:scale-95 transition-all flex items-center justify-center gap-2 group text-sm"
            >
              <span>Download on Google Play</span>
              <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
            </a>

            <a
              href={APP_CONFIG.routes.exploreCharacters}
              className="w-full sm:w-auto px-8 py-4 rounded-full font-semibold text-muted hover:text-white bg-white/5 hover:bg-white/10 border border-white/10 transition-all flex items-center justify-center gap-2 text-sm"
            >
              <MessageSquare className="w-4 h-4 text-accent-violet" />
              <span>Explore Characters</span>
            </a>
          </div>

          <div className="pt-4 text-xs text-muted-dark">
            <span>50 Free Daily Messages • Android & Web • 100% Private</span>
          </div>

        </div>
      </div>
    </section>
  );
}
