import { Sparkles, Heart, ArrowRight, Volume2, Star } from "lucide-react";
import Image from "next/image";
import { APP_CONFIG } from "@/lib/config";

export default function Hero() {
  return (
    <section className="relative min-h-[92vh] flex items-center justify-center pt-28 pb-16 overflow-hidden bg-hero-glow">
      {/* Multi-layered ambient lighting and glow rings */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[750px] h-[750px] bg-primary/15 rounded-full blur-[170px] pointer-events-none -z-10" />
      <div className="absolute top-1/3 left-1/4 w-[500px] h-[500px] bg-accent-violet/15 rounded-full blur-[150px] pointer-events-none -z-10" />
      <div className="absolute bottom-10 right-1/4 w-[400px] h-[400px] bg-cyan-500/10 rounded-full blur-[140px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-8 items-center">

          {/* Left Column: Headlines & Call to Actions */}
          <div className="lg:col-span-7 space-y-6 text-center lg:text-left">
            {/* Top Micro-Pill */}
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-surface-card border border-white/10 shadow-inner">
              <span className="w-2 h-2 rounded-full bg-primary animate-pulse" />
              <span className="text-xs font-semibold text-muted">
                Next-Generation AI Companion & Anime Roleplay
              </span>
            </div>

            {/* Main Headline */}
            <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-extrabold text-white tracking-tight leading-[1.08]">
              Meet someone who <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary via-accent-purple to-accent-cyan">
                truly gets you.
              </span>
            </h1>

            {/* Sub-headline */}
            <p className="text-base sm:text-lg text-muted max-w-xl mx-auto lg:mx-0 leading-relaxed">
              Expressive AI characters with heartfelt personalities, persistent long-term memory, and natural anime roleplay conversations.
            </p>

            {/* Action CTAs */}
            <div className="flex flex-col sm:flex-row items-center justify-center lg:justify-start gap-4 pt-2">
              <a
                href={APP_CONFIG.playStoreUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="w-full sm:w-auto px-8 py-4 rounded-full font-bold text-white bg-gradient-to-r from-primary via-primary-hover to-accent-violet shadow-xl shadow-primary/30 hover:shadow-primary/50 hover:scale-[1.02] active:scale-[0.98] transition-all flex items-center justify-center gap-2 group"
              >
                <span>Download on Google Play</span>
                <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
              </a>

              <a
                href="#preview"
                className="w-full sm:w-auto px-7 py-4 rounded-full font-semibold text-muted hover:text-white bg-surface-card/80 hover:bg-surface-elevated border border-white/10 hover:border-white/20 transition-all flex items-center justify-center gap-2"
              >
                <Sparkles className="w-4 h-4 text-accent-violet" />
                <span>Try Live Demo</span>
              </a>
            </div>

            {/* Trust Highlights */}
            <div className="pt-6 border-t border-white/5 flex flex-wrap items-center justify-center lg:justify-start gap-6 text-xs text-muted-soft font-medium">
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-emerald-400" />
                <span>50 Free Messages Daily</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-primary" />
                <span>10x VIP Allowance Boost</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-accent-cyan" />
                <span>100% Private & Safe</span>
              </div>
            </div>
          </div>

          {/* Right Column: Hero Companion Card */}
          <div className="lg:col-span-5 relative flex items-center justify-center">
            {/* Ambient Background Radial Glow */}
            <div className="absolute inset-0 bg-gradient-radial from-primary/30 via-accent-violet/20 to-transparent blur-3xl -z-10 rounded-full" />

            {/* Main Hero Card */}
            <div className="relative w-full max-w-md rounded-[32px] bg-[#110F1D]/90 border border-white/20 p-4 shadow-2xl shadow-black/95 backdrop-blur-2xl group transition-all duration-500 hover:border-primary/40">

              {/* Status Header */}
              <div className="flex items-center justify-between pb-3 px-2 border-b border-white/10 mb-3">
                <span className="font-display text-xs font-extrabold tracking-wider text-white uppercase">
                  Flagship Companion
                </span>
                <div className="flex items-center gap-1.5 text-[10px] text-emerald-400 font-semibold">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                  <span>Online • Streaming AI</span>
                </div>
              </div>

              {/* High-Resolution Portrait Container */}
              <div className="relative h-[380px] sm:h-[440px] rounded-2xl overflow-hidden bg-[#0A0912] shadow-inner">
                <Image
                  src="/images/lashara_logo.jpg"
                  alt="Lashara AI Companion"
                  fill
                  priority
                  sizes="(max-width: 768px) 100vw, 440px"
                  className="object-cover object-center group-hover:scale-105 transition-transform duration-700"
                />

                {/* Vignette Gradients */}
                <div className="absolute inset-0 bg-gradient-to-t from-[#0E0D18] via-transparent to-black/30" />

                {/* Category Pill */}
                <div className="absolute top-3 left-3 px-3 py-1 rounded-full bg-black/60 backdrop-blur-md text-[11px] font-bold text-white border border-white/15">
                  Romance & Empathy
                </div>

                {/* Rating Badge */}
                <div className="absolute top-3 right-3 px-2.5 py-1 rounded-full bg-amber-400/90 backdrop-blur-md text-black text-[10px] font-black flex items-center gap-1 shadow-md">
                  <Star className="w-3 h-3 fill-black text-black" />
                  <span>5.0</span>
                </div>

                {/* Animated Voice Waveform Strip */}
                <div className="absolute bottom-16 left-3 right-3 p-2.5 rounded-xl bg-black/75 backdrop-blur-md border border-white/10 flex items-center justify-between shadow-lg">
                  <div className="flex items-center gap-2">
                    <div className="w-6 h-6 rounded-lg bg-primary/20 flex items-center justify-center text-primary">
                      <Volume2 className="w-3.5 h-3.5" />
                    </div>
                    <span className="text-[11px] font-semibold text-white/90">
                      Emotional Dialogue
                    </span>
                  </div>
                  {/* Equalizer Audio Waves */}
                  <div className="flex items-center gap-1">
                    <span className="w-1 h-3 bg-primary rounded-full animate-bounce [animation-delay:-0.3s]" />
                    <span className="w-1 h-5 bg-accent-violet rounded-full animate-bounce [animation-delay:-0.15s]" />
                    <span className="w-1 h-2 bg-accent-cyan rounded-full animate-bounce" />
                    <span className="w-1 h-4 bg-primary rounded-full animate-bounce [animation-delay:-0.2s]" />
                  </div>
                </div>

                {/* Bottom Persona Speech Bubble */}
                <div className="absolute bottom-3 left-3 right-3 space-y-0.5">
                  <h3 className="font-display text-lg font-bold text-white tracking-wide flex items-center gap-2">
                    <span>Lashara</span>
                    <span className="text-[10px] font-normal text-muted-soft">
                      (Flagship Companion)
                    </span>
                  </h3>
                  <p className="text-xs text-primary-light italic line-clamp-1">
                    "Hey friend... I was hoping you'd stop by today. Ready to talk?"
                  </p>
                </div>
              </div>

              {/* Floating Orbiting Pill Badges */}
              <div className="absolute -top-4 -left-4 hidden sm:flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-surface-elevated/95 border border-white/15 shadow-2xl backdrop-blur-md animate-float">
                <div className="w-7 h-7 rounded-xl bg-primary/20 text-primary flex items-center justify-center">
                  <Heart className="w-4 h-4 fill-primary text-primary" />
                </div>
                <div className="text-left">
                  <div className="text-[10px] text-muted-soft font-medium">Memory Retention</div>
                  <div className="text-xs font-bold text-white">99.4% Emotional IQ</div>
                </div>
              </div>

              <div className="absolute -bottom-4 -right-4 hidden sm:flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-surface-elevated/95 border border-white/15 shadow-2xl backdrop-blur-md animate-float [animation-delay:1.5s]">
                <div className="w-7 h-7 rounded-xl bg-accent-cyan/20 text-accent-cyan flex items-center justify-center">
                  <Sparkles className="w-4 h-4" />
                </div>
                <div className="text-left">
                  <div className="text-[10px] text-muted-soft font-medium">Response Latency</div>
                  <div className="text-xs font-bold text-white">&lt;1.2s Real-Time</div>
                </div>
              </div>

            </div>
          </div>

        </div>
      </div>
    </section>
  );
}
