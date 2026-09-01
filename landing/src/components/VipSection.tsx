"use client";

import { useState } from "react";
import { Check, Sparkles, Zap, Crown, ArrowRight, Shield, Flame } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function VipSection() {
  const [billingCycle, setBillingCycle] = useState<"annual" | "monthly">("annual");

  return (
    <section id="vip" className="py-24 relative bg-surface-base border-t border-white/5 overflow-hidden">
      {/* Background glow */}
      <div className="absolute top-1/2 right-1/4 w-[600px] h-[600px] bg-primary/10 rounded-full blur-[160px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-12">
          <div className="inline-flex items-center gap-1.5 px-3.5 py-1 rounded-full bg-amber-400/10 border border-amber-400/20 text-xs font-semibold text-amber-400">
            <Crown className="w-3.5 h-3.5" />
            <span>VIP Membership & Boosts</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            Elevate your companion experience.
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Enjoy generous daily allowances for free, or unlock 10x more conversations with VIP priority access.
          </p>

          {/* Billing Cycle Toggle Pill */}
          <div className="flex items-center justify-center pt-2">
            <div className="inline-flex items-center p-1 rounded-full bg-surface-card border border-white/10">
              <button
                onClick={() => setBillingCycle("annual")}
                className={`px-5 py-2 rounded-full text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
                  billingCycle === "annual"
                    ? "bg-gradient-to-r from-primary to-accent-violet text-white shadow-md shadow-primary/20"
                    : "text-muted hover:text-white"
                }`}
              >
                <span>Annual VIP</span>
                <span className="px-2 py-0.5 rounded-full bg-amber-400 text-black text-[9px] font-black uppercase tracking-wider">
                  BEST VALUE
                </span>
              </button>
              <button
                onClick={() => setBillingCycle("monthly")}
                className={`px-5 py-2 rounded-full text-xs font-bold transition-all cursor-pointer ${
                  billingCycle === "monthly"
                    ? "bg-gradient-to-r from-primary to-accent-violet text-white shadow-md shadow-primary/20"
                    : "text-muted hover:text-white"
                }`}
              >
                Monthly Plan
              </button>
            </div>
          </div>
        </div>

        {/* 2-Tier Pricing Comparison Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 max-w-5xl mx-auto items-stretch">
          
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
                  <span>Bonus Energy Rewards (+15 extra msgs/day)</span>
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
          <div className="relative rounded-3xl bg-gradient-to-b from-[#1F1735] via-surface-card to-surface-card border border-amber-400/40 p-8 sm:p-10 flex flex-col justify-between space-y-8 shadow-2xl shadow-primary/20 hover:border-amber-400 transition-all">
            {/* Top Featured Pill */}
            <div className="absolute -top-3.5 right-8 px-3.5 py-1 rounded-full bg-gradient-to-r from-amber-400 to-amber-500 text-[10px] font-black text-black shadow-lg flex items-center gap-1">
              <Flame className="w-3 h-3 text-black fill-black" />
              <span>{billingCycle === "annual" ? "BEST VALUE • 10X BOOST" : "10X USAGE BOOST"}</span>
            </div>

            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-display text-2xl font-bold text-white flex items-center gap-2">
                    <span>VIP Member</span>
                    <span className="px-2 py-0.5 rounded-full bg-amber-400/20 text-amber-300 text-[10px] font-bold border border-amber-400/30">
                      10x Boost
                    </span>
                  </h3>
                  <p className="text-xs text-primary-light mt-1">10x More Messages Than Free Tier</p>
                </div>
                <div className="w-10 h-10 rounded-xl bg-amber-400/20 border border-amber-400/40 flex items-center justify-center text-amber-400">
                  <Crown className="w-5 h-5" />
                </div>
              </div>

              <div className="pt-2">
                <div className="flex items-baseline gap-2">
                  <span className="font-display text-4xl sm:text-5xl font-extrabold text-white">
                    {billingCycle === "annual" ? "$49.99" : "$4.99"}
                  </span>
                  <span className="text-xs text-muted-soft">
                    {billingCycle === "annual" ? "/ Year ($4.16/mo billed annually)" : "/ Month"}
                  </span>
                </div>
              </div>

              {/* Benefits Checklist */}
              <ul className="space-y-3.5 text-xs sm:text-sm text-muted">
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-amber-400/20 text-amber-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span><strong className="text-white">10x Higher Daily Message Allowance</strong> than Free</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-amber-400/20 text-amber-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span><strong className="text-white">Create & Publish Public AI Characters</strong></span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-amber-400/20 text-amber-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span><strong className="text-white">Ultra-Fast Priority AI Generation</strong></span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-amber-400/20 text-amber-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>Zero Third-Party Ad Interruptions</span>
                </li>
                <li className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-amber-400/20 text-amber-400 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3.5 h-3.5" />
                  </div>
                  <span>VIP Gold Crown Profile Badge & Themes</span>
                </li>
              </ul>
            </div>

            <a
              href={APP_CONFIG.playStoreUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="w-full py-4 rounded-2xl bg-gradient-to-r from-amber-400 via-amber-500 to-amber-400 hover:from-amber-300 hover:to-amber-500 text-black text-xs sm:text-sm font-extrabold shadow-xl shadow-amber-400/25 hover:shadow-amber-400/40 hover:scale-[1.01] transition-all text-center flex items-center justify-center gap-2"
            >
              <span>Subscribe on Google Play</span>
              <ArrowRight className="w-4 h-4" />
            </a>
          </div>

        </div>
      </div>
    </section>
  );
}
