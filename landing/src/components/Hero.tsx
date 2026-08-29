"use client";

import { Sparkles, MessageCircle, Heart, Shield, ArrowRight, Play } from "lucide-react";
import Image from "next/image";
import { APP_CONFIG } from "@/lib/config";

export default function Hero() {
  return (
    <section className="relative min-h-[92vh] flex items-center justify-center pt-28 pb-16 overflow-hidden bg-hero-glow">
      {/* Ambient background particles and glow rings */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-primary/10 rounded-full blur-[140px] pointer-events-none -z-10" />
      <div className="absolute top-1/3 left-1/4 w-[400px] h-[400px] bg-accent-violet/10 rounded-full blur-[120px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-8 items-center">
          
          {/* Left Column: Headlines & Action Triggers */}
          <div className="lg:col-span-7 space-y-6 text-center lg:text-left">
            {/* Top Micro-Pill */}
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-surface-card border border-white/10 shadow-inner">
              <span className="w-2 h-2 rounded-full bg-primary animate-pulse" />
              <span className="text-xs font-medium text-muted">
                Next-Generation AI Companion Experience
              </span>
            </div>

            {/* Main Headline */}
            <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-extrabold text-white tracking-tight leading-[1.1]">
              Meet someone who <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary via-accent-purple to-accent-cyan">
                gets you.
              </span>
            </h1>

            {/* Sub-headline */}
            <p className="text-base sm:text-lg text-muted max-w-xl mx-auto lg:mx-0 leading-relaxed">
              AI companions with distinct personalities, heartfelt stories, and natural conversations made to feel genuinely personal.
            </p>

            {/* Action CTAs */}
            <div className="flex flex-col sm:flex-row items-center justify-center lg:justify-start gap-4 pt-2">
              <a
                href={APP_CONFIG.playStoreUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="w-full sm:w-auto px-8 py-4 rounded-full font-semibold text-white bg-gradient-to-r from-primary via-primary-hover to-accent-violet shadow-xl shadow-primary/30 hover:shadow-primary/50 hover:scale-[1.02] active:scale-[0.98] transition-all flex items-center justify-center gap-2 group"
              >
                <span>Download on Google Play</span>
                <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
              </a>

              <a
                href={APP_CONFIG.routes.exploreCharacters}
                className="w-full sm:w-auto px-7 py-4 rounded-full font-medium text-muted hover:text-white bg-surface-card/80 hover:bg-surface-elevated border border-white/10 hover:border-white/20 transition-all flex items-center justify-center gap-2"
              >
                <Sparkles className="w-4 h-4 text-accent-violet" />
                <span>Explore Characters</span>
              </a>
            </div>

            {/* Trust Highlights */}
            <div className="pt-6 border-t border-white/5 flex flex-wrap items-center justify-center lg:justify-start gap-6 text-xs text-muted-soft">
              <div className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                <span>50 Free Messages Daily</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                <span>Expressive Roleplay & Dialogue</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-accent-cyan" />
                <span>No Credit Card Required</span>
              </div>
            </div>
          </div>

          {/* Right Column: Hero Character Showcase Card Composition */}
          <div className="lg:col-span-5 relative flex items-center justify-center">
            {/* Ambient Background Radial */}
            <div className="absolute inset-0 bg-gradient-radial from-primary/20 via-accent-violet/10 to-transparent blur-2xl -z-10 rounded-3xl" />

            {/* Main Interactive Card */}
            <div className="relative w-full max-w-md rounded-3xl bg-surface-card/90 border border-white/15 p-4 shadow-2xl shadow-black/80 backdrop-blur-xl group hover:border-primary/40 transition-all duration-500">
              
              {/* Image Container with Top Badge */}
              <div className="relative h-[380px] sm:h-[420px] rounded-2xl overflow-hidden bg-surface-base">
                <Image
                  src="/images/lashara_logo.jpg"
                  alt="Lashara - AI Companion"
                  fill
                  priority
                  sizes="(max-width: 768px) 100vw, 400px"
                  className="object-cover object-top group-hover:scale-105 transition-transform duration-700"
                />
                
                {/* Overlay Vignette Gradient */}
                <div className="absolute inset-0 bg-gradient-to-t from-[#0E0D18] via-transparent to-black/30" />

                {/* Top Status Pill */}
                <div className="absolute top-3 left-3 px-3 py-1 rounded-full bg-black/60 backdrop-blur-md border border-white/15 text-[11px] font-medium text-white flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                  <span>Online Now</span>
                </div>

                {/* Category Badge */}
                <div className="absolute top-3 right-3 px-3 py-1 rounded-full bg-primary/80 backdrop-blur-md text-[11px] font-semibold text-white shadow-sm">
                  Flagship Companion
                </div>

                {/* Bottom Character Info */}
                <div className="absolute bottom-4 left-4 right-4 space-y-1">
                  <h3 className="font-display text-xl font-bold text-white tracking-wide">
                    Lashara
                  </h3>
                  <p className="text-xs text-muted line-clamp-2">
                    "Hey there... I was hoping you&apos;d stop by today. Ready to talk about anything on your mind?"
                  </p>
                </div>
              </div>

              {/* Floating Orbiting Pill Badges */}
              <div className="absolute -top-4 -left-4 hidden sm:flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-surface-elevated/90 border border-white/15 shadow-xl backdrop-blur-md animate-float">
                <div className="w-6 h-6 rounded-lg bg-primary/20 text-primary flex items-center justify-center">
                  <Heart className="w-3.5 h-3.5 fill-primary" />
                </div>
                <div className="text-left">
                  <div className="text-[10px] text-muted-soft">Relationship</div>
                  <div className="text-xs font-semibold text-white">Childhood Friend</div>
                </div>
              </div>

              <div className="absolute -bottom-4 -right-4 hidden sm:flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-surface-elevated/90 border border-white/15 shadow-xl backdrop-blur-md animate-float [animation-delay:2s]">
                <div className="w-6 h-6 rounded-lg bg-accent-cyan/20 text-accent-cyan flex items-center justify-center">
                  <Shield className="w-3.5 h-3.5" />
                </div>
                <div className="text-left">
                  <div className="text-[10px] text-muted-soft">Privacy</div>
                  <div className="text-xs font-semibold text-white">Private & Safe</div>
                </div>
              </div>

            </div>
          </div>

        </div>
      </div>
    </section>
  );
}
