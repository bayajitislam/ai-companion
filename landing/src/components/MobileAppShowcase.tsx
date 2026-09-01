import Image from "next/image";
import { Smartphone, Zap, MessageSquare, ShieldCheck, Download, Star, Sparkles } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function MobileAppShowcase() {
  return (
    <section className="py-24 relative bg-[#07070D] border-t border-white/5 overflow-hidden">
      {/* Multi-layered ambient lighting */}
      <div className="absolute top-1/2 left-1/3 w-[650px] h-[650px] bg-primary/15 rounded-full blur-[170px] pointer-events-none -z-10" />
      <div className="absolute top-1/3 right-1/4 w-[450px] h-[450px] bg-accent-violet/10 rounded-full blur-[150px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">

          {/* Left Column: Mobile Features & Google Play Link */}
          <div className="lg:col-span-6 space-y-6 text-center lg:text-left">
            <div className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-xs font-semibold text-emerald-400">
              <Smartphone className="w-3.5 h-3.5" />
              <span>Native Android App Live</span>
            </div>

            <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight leading-tight">
              Lashara, wherever <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-accent-cyan">
                you are.
              </span>
            </h2>

            <p className="text-base text-muted leading-relaxed max-w-xl mx-auto lg:mx-0">
              Take your companions with you wherever you go. Enjoy buttery-smooth animations, instant push check-ins, and dark glassmorphic design built specifically for mobile screens.
            </p>

            {/* Mobile Feature Checklist */}
            <div className="space-y-3 pt-2 text-left max-w-md mx-auto lg:mx-0">
              <div className="flex items-center gap-3.5 p-3.5 rounded-2xl bg-surface-card/90 border border-white/10 hover:border-primary/40 transition-all">
                <div className="w-9 h-9 rounded-xl bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
                  <Zap className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-bold text-white">Daily Rewarded Bonus Energy</h4>
                  <p className="text-[11px] text-muted-soft">Earn extra message grants daily with quick energy bonuses.</p>
                </div>
              </div>

              <div className="flex items-center gap-3.5 p-3.5 rounded-2xl bg-surface-card/90 border border-white/10 hover:border-primary/40 transition-all">
                <div className="w-9 h-9 rounded-xl bg-accent-violet/20 text-accent-violet flex items-center justify-center flex-shrink-0">
                  <MessageSquare className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-bold text-white">Real-Time Streaming Roleplay</h4>
                  <p className="text-[11px] text-muted-soft">Ultra low-latency WebSocket streaming with rich emotion formatting.</p>
                </div>
              </div>

              <div className="flex items-center gap-3.5 p-3.5 rounded-2xl bg-surface-card/90 border border-white/10 hover:border-primary/40 transition-all">
                <div className="w-9 h-9 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0">
                  <ShieldCheck className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-bold text-white">Encrypted & Private Sessions</h4>
                  <p className="text-[11px] text-muted-soft">Encrypted local session credentials and secure guest account support.</p>
                </div>
              </div>
            </div>

            {/* Google Play Store Badge CTA */}
            <div className="pt-4 flex flex-col sm:flex-row items-center justify-center lg:justify-start gap-4">
              <a
                href={APP_CONFIG.playStoreUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="px-7 py-3.5 rounded-2xl bg-gradient-to-r from-primary to-accent-violet text-white font-bold transition-all flex items-center gap-3 shadow-xl shadow-primary/30 hover:scale-105 group"
              >
                <Download className="w-4 h-4 group-hover:translate-y-0.5 transition-transform" />
                <div className="text-left">
                  <div className="text-[10px] uppercase tracking-wider text-white/80">Download on</div>
                  <div className="text-xs font-extrabold text-white">Google Play Store</div>
                </div>
              </a>

              <div className="text-xs font-semibold text-muted-soft">
                <span>Free on Google Play • 50 Free Daily Msgs</span>
              </div>
            </div>
          </div>

          {/* Right Column: High-Fidelity Native Smartphone Frame with Real Lashara App Screenshot */}
          <div className="lg:col-span-6 flex items-center justify-center">
            <div className="relative group">
              {/* Outer Ambient Neon Glow Halo */}
              <div className="absolute -inset-4 bg-gradient-to-r from-primary/40 via-accent-violet/30 to-accent-cyan/30 rounded-[50px] blur-2xl opacity-75 group-hover:opacity-100 transition-opacity duration-500 -z-10" />

              {/* Phone Device Bezel Shell */}
              <div className="relative w-[300px] sm:w-[330px] rounded-[44px] p-3 bg-gradient-to-b from-[#2A263D] via-[#161426] to-[#12101F] border-2 border-white/20 shadow-2xl shadow-black/95 backdrop-blur-2xl">

                {/* Phone Speaker & Camera Notch Bar */}
                <div className="absolute top-4 left-1/2 -translate-x-1/2 w-20 h-4 bg-black rounded-full z-20 flex items-center justify-center">
                  <div className="w-2.5 h-2.5 rounded-full bg-[#1A1A26] mr-2" />
                  <div className="w-1.5 h-1.5 rounded-full bg-[#101018]" />
                </div>

                {/* Actual Real Lashara App Screenshot Screen */}
                <div className="relative rounded-[36px] overflow-hidden bg-[#0A0912] h-[640px] sm:h-[680px] w-full border border-black shadow-inner">
                  <Image
                    src="/images/app_preview.png"
                    alt="Lashara Mobile App Explore Characters Screen"
                    fill
                    priority
                    sizes="(max-width: 768px) 100vw, 340px"
                    className="object-cover object-top group-hover:scale-[1.02] transition-transform duration-500"
                  />
                </div>
              </div>

              {/* Floating Orbiting App Store Badge */}
              <div className="absolute -bottom-4 -left-6 hidden sm:flex items-center gap-2.5 px-4 py-2.5 rounded-2xl bg-surface-elevated/95 border border-white/20 shadow-2xl backdrop-blur-xl">
                <div className="w-7 h-7 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
                  <Sparkles className="w-4 h-4" />
                </div>
                <div className="text-left">
                  <div className="text-[10px] text-muted-soft font-semibold">Native Flutter 3.x</div>
                  <div className="text-xs font-extrabold text-white">60 FPS Smooth UI</div>
                </div>
              </div>
            </div>
          </div>

        </div>
      </div>
    </section>
  );
}
