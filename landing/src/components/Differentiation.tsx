import { Sparkles, MessageCircleHeart, History, Clock, ShieldCheck } from "lucide-react";
import { PLATFORM_FEATURES } from "@/data/features";

const ICON_MAP: Record<string, any> = {
  Sparkles: Sparkles,
  MessageCircleHeart: MessageCircleHeart,
  History: History,
  Clock: Clock,
};

export default function Differentiation() {
  return (
    <section id="features" className="py-24 relative bg-[#07070D] overflow-hidden">
      {/* Glow highlight */}
      <div className="absolute top-1/3 right-10 w-96 h-96 bg-accent-violet/10 rounded-full blur-[140px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-16">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-accent-violet/10 border border-accent-violet/20 text-xs font-semibold text-accent-violetLight">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Built Differently</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            Not just another chatbot.
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Lashara is built around characters — each with their own personality, style, and natural way of talking.
          </p>
        </div>

        {/* 4 Feature Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {PLATFORM_FEATURES.map((feat) => {
            const Icon = ICON_MAP[feat.iconName] || Sparkles;
            return (
              <div
                key={feat.number}
                className="group relative rounded-3xl bg-surface-card/70 border border-white/10 hover:border-white/20 p-8 transition-all duration-300 hover:shadow-xl hover:shadow-primary/5 flex flex-col justify-between"
              >
                {/* Header Row */}
                <div className="flex items-start justify-between gap-4 mb-6">
                  <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-white/10 to-white/5 border border-white/10 flex items-center justify-center text-primary group-hover:scale-110 transition-transform">
                    <Icon className="w-6 h-6" />
                  </div>
                  <span className="font-mono text-xs font-bold text-muted-soft tracking-wider px-3 py-1 rounded-full bg-white/5">
                    {feat.number}
                  </span>
                </div>

                {/* Content */}
                <div className="space-y-2">
                  <h3 className="font-display text-xl font-bold text-white tracking-tight group-hover:text-primary transition-colors">
                    {feat.title}
                  </h3>
                  <p className="text-sm font-medium text-accent-violetLight">
                    {feat.tagline}
                  </p>
                  <p className="text-xs sm:text-sm text-muted leading-relaxed pt-2">
                    {feat.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Bottom Micro-Guarantee */}
        <div className="mt-12 p-4 rounded-2xl bg-surface-card/40 border border-white/5 flex items-center justify-center gap-3 text-xs text-muted max-w-2xl mx-auto text-center">
          <ShieldCheck className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>
            Server-side token encryption & isolated memory summaries ensure your conversations stay private.
          </span>
        </div>
      </div>
    </section>
  );
}
