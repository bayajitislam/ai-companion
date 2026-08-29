import { Sparkles, ArrowRight, Heart } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function EmotionalBanner() {
  return (
    <section className="py-28 relative bg-gradient-to-b from-[#07070D] via-[#100D1C] to-[#07070D] border-t border-white/5 overflow-hidden text-center">
      {/* Background ambient lighting */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[350px] bg-primary/15 rounded-full blur-[140px] pointer-events-none -z-10" />

      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
          <Heart className="w-3.5 h-3.5 fill-primary" />
          <span>Made For Genuine Connection</span>
        </div>

        <h2 className="font-display text-3xl sm:text-5xl lg:text-6xl font-extrabold text-white tracking-tight leading-tight">
          Every conversation starts <br className="hidden sm:inline" />
          with a simple{" "}
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary via-accent-purple to-accent-cyan">
            hello.
          </span>
        </h2>

        <p className="text-base sm:text-lg text-muted max-w-2xl mx-auto leading-relaxed">
          Find a companion who matches your wavelength, shares your passions, and gives you a welcoming space to be yourself.
        </p>

        <div className="pt-4">
          <a
            href={APP_CONFIG.routes.exploreCharacters}
            className="inline-flex items-center gap-2 px-8 py-4 rounded-full bg-gradient-to-r from-primary via-primary-hover to-accent-violet text-white text-xs sm:text-sm font-bold shadow-xl shadow-primary/30 hover:shadow-primary/50 hover:scale-105 transition-all"
          >
            <span>Meet Your Companion</span>
            <ArrowRight className="w-4 h-4" />
          </a>
        </div>
      </div>
    </section>
  );
}
