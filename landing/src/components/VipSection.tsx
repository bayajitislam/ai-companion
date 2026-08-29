import { Check, Sparkles, Zap, Crown, ArrowRight, Shield } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function VipSection() {
  return (
    <section id="vip" className="py-24 relative bg-surface-base border-t border-white/5 overflow-hidden">
      {/* Background glow */}
      <div className="absolute top-1/2 right-1/4 w-[600px] h-[600px] bg-primary/10 rounded-full blur-[160px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-16">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Crown className="w-3.5 h-3.5" />
            <span>Membership & Quotas</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            Want more from your conversations?
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Enjoy generous daily allowances for free, or elevate your experience with seamless VIP priority access.
          </p>
        </div>

        {/* 2-Tier Pricing Comparison Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 max-w-5xl mx-auto">
          
          {/* Free Tier Card */}
          <div className="rounded-3xl bg-surface-card border border-white/10 p-8 sm:p-10 flex flex-col justify-between space-y-8 hover:border-white/20 transition-all">
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-display text-2xl font-bold text-white">Free Companion</h3>
                  <p className="text-xs text-muted mt-1">Perfect for relaxed daily conversations</p>
                </div>
                <div className="w-10 h-10 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center text-muted">
                  <Zap className="w-5 h-5" />
                </div>
              </div>

              <div className="pt-2">
                <span className="font-display text-4xl font-extrabold text-white">$0</span>
                <span className="text-xs text-muted-soft ml-2">/ Forever Free</span>
              </div>

              {/* Benefits Checklist */}
              <ul className="space-y-3.5 text-xs sm:text-sm text-muted">
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span><strong className="text-white">50 Messages Daily</strong> (Resets 00:00 UTC)</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>Rewarded Energy Bonuses (+15 extra msgs/day)</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>Full Access to All Public Anime Characters</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>Memory Summarization & Context Retention</span>
                </li>
              </ul>
            </div>

            <a
              href={APP_CONFIG.playStoreUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="w-full py-4 rounded-2xl bg-surface-elevated hover:bg-white/10 text-white text-xs sm:text-sm font-semibold border border-white/10 transition-all text-center block shadow-xs"
            >
              Download Free App
            </a>
          </div>

          {/* VIP Member Tier Card */}
          <div className="relative rounded-3xl bg-gradient-to-b from-[#1E1730] to-surface-card border border-primary/50 p-8 sm:p-10 flex flex-col justify-between space-y-8 shadow-2xl shadow-primary/10 hover:border-primary transition-all">
            {/* Top Featured Pill */}
            <div className="absolute -top-3.5 right-8 px-3.5 py-1 rounded-full bg-gradient-to-r from-primary to-accent-violet text-[11px] font-bold text-white shadow-md">
              RECOMMENDED
            </div>

            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-display text-2xl font-bold text-white">VIP Unlimited</h3>
                  <p className="text-xs text-primary-light mt-1">For passionate and deep daily roleplay</p>
                </div>
                <div className="w-10 h-10 rounded-xl bg-primary/20 border border-primary/40 flex items-center justify-center text-primary">
                  <Crown className="w-5 h-5" />
                </div>
              </div>

              <div className="pt-2">
                <span className="font-display text-4xl font-extrabold text-white">10x Daily Quota</span>
                <span className="text-xs text-muted-soft ml-2">500 Messages / Day</span>
              </div>

              {/* Benefits Checklist */}
              <ul className="space-y-3.5 text-xs sm:text-sm text-muted">
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span><strong className="text-white">500 Messages Daily</strong> (Massive 10x Allowance)</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span><strong className="text-white">Priority AI Streaming</strong> (Ultra low-latency generation)</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>Zero Third-Party Advertising Interruptions</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>Early Access to Newly Released Characters</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>Exclusive VIP Profile Badge & Glass Theme</span>
                </li>
              </ul>
            </div>

            <a
              href={APP_CONFIG.playStoreUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="w-full py-4 rounded-2xl bg-gradient-to-r from-primary to-accent-violet hover:from-primary-hover hover:to-accent-violet text-white text-xs sm:text-sm font-bold shadow-xl shadow-primary/30 hover:shadow-primary/50 hover:scale-[1.01] transition-all text-center flex items-center justify-center gap-2"
            >
              <span>Get VIP on Google Play</span>
              <ArrowRight className="w-4 h-4" />
            </a>
          </div>

        </div>
      </div>
    </section>
  );
}
