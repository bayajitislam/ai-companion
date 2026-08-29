import Image from "next/image";
import { Smartphone, Zap, MessageSquare, ShieldCheck, Download, Star } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

export default function MobileAppShowcase() {
  return (
    <section className="py-24 relative bg-[#07070D] border-t border-white/5 overflow-hidden">
      {/* Background glow */}
      <div className="absolute top-1/2 left-1/3 w-[600px] h-[600px] bg-primary/10 rounded-full blur-[160px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          
          {/* Left Column: Mobile Features & Google Play Link */}
          <div className="lg:col-span-6 space-y-6 text-center lg:text-left">
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-xs font-semibold text-emerald-400">
              <Smartphone className="w-3.5 h-3.5" />
              <span>Native Android App Available</span>
            </div>

            <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight leading-tight">
              Lashara, wherever <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-accent-cyan">
                you are.
              </span>
            </h2>

            <p className="text-base text-muted leading-relaxed">
              Take your companions with you wherever you go. Enjoy buttery-smooth 60fps animations, instant push notification check-ins, and dark glassmorphic design built specifically for mobile screens.
            </p>

            {/* Mobile Feature Checklist */}
            <div className="space-y-3.5 pt-2 text-left max-w-md mx-auto lg:mx-0">
              <div className="flex items-center gap-3 p-3 rounded-2xl bg-surface-card border border-white/5">
                <div className="w-8 h-8 rounded-xl bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
                  <Zap className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-bold text-white">Daily Rewarded Bonus Energy</h4>
                  <p className="text-[11px] text-muted-soft">Earn +15 extra message grants daily with quick energy bonuses.</p>
                </div>
              </div>

              <div className="flex items-center gap-3 p-3 rounded-2xl bg-surface-card border border-white/5">
                <div className="w-8 h-8 rounded-xl bg-accent-violet/20 text-accent-violetLight flex items-center justify-center flex-shrink-0">
                  <MessageSquare className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-bold text-white">Real-Time Streaming Dialogue</h4>
                  <p className="text-[11px] text-muted-soft">Low-latency WebSocket streaming with roleplay action formatting.</p>
                </div>
              </div>

              <div className="flex items-center gap-3 p-3 rounded-2xl bg-surface-card border border-white/5">
                <div className="w-8 h-8 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center flex-shrink-0">
                  <ShieldCheck className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-bold text-white">Secure Local Token Vault</h4>
                  <p className="text-[11px] text-muted-soft">Encrypted local session credentials via Android Keystore storage.</p>
                </div>
              </div>
            </div>

            {/* Google Play Store Badge CTA */}
            <div className="pt-4 flex flex-col sm:flex-row items-center justify-center lg:justify-start gap-4">
              <a
                href={APP_CONFIG.playStoreUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="px-6 py-3.5 rounded-2xl bg-surface-card hover:bg-surface-elevated border border-white/15 hover:border-primary/40 transition-all flex items-center gap-3 shadow-lg group"
              >
                <div className="w-8 h-8 rounded-lg bg-white/10 flex items-center justify-center text-primary group-hover:scale-110 transition-transform">
                  <Download className="w-4 h-4" />
                </div>
                <div className="text-left">
                  <div className="text-[10px] uppercase tracking-wider text-muted-soft">Get it on</div>
                  <div className="text-xs font-bold text-white">Google Play Store</div>
                </div>
              </a>

              <div className="text-xs font-semibold text-muted-soft">
                <span>Free on Google Play • Instant Setup</span>
              </div>
            </div>
          </div>

          {/* Right Column: Sleek Phone Mockup */}
          <div className="lg:col-span-6 flex items-center justify-center">
            <div className="relative w-[280px] sm:w-[320px] rounded-[42px] p-3.5 bg-gradient-to-b from-white/20 via-white/5 to-white/10 border border-white/20 shadow-2xl shadow-black backdrop-blur-2xl">
              {/* Phone Screen Canvas */}
              <div className="relative rounded-[32px] overflow-hidden bg-[#0B0A12] border border-black h-[580px] flex flex-col justify-between">
                
                {/* Top Notch & Status */}
                <div className="pt-3 px-6 pb-2 flex items-center justify-between text-[10px] text-muted-soft font-mono">
                  <span>9:41</span>
                  <div className="w-16 h-4 rounded-full bg-black mx-auto" />
                  <span>5G 100%</span>
                </div>

                {/* Simulated Lashara Mobile App Header */}
                <div className="px-4 py-2 flex items-center justify-between border-b border-white/5">
                  <span className="font-display text-sm font-bold text-white tracking-wider">LASHARA</span>
                  <div className="flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-primary/20 text-primary text-[10px] font-bold">
                    <Zap className="w-3 h-3" />
                    <span>50 Msgs</span>
                  </div>
                </div>

                {/* Simulated Character Card Carousel in App */}
                <div className="p-4 space-y-3 flex-1 flex flex-col justify-center">
                  <div className="relative h-64 rounded-2xl overflow-hidden border border-white/10 bg-surface-card">
                    <Image
                      src="/images/lashara_logo.jpg"
                      alt="Lashara App Screen"
                      fill
                      className="object-cover"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-transparent to-transparent" />
                    <div className="absolute bottom-3 left-3 right-3">
                      <span className="text-[10px] px-2 py-0.5 rounded-md bg-primary text-white font-bold">Companion</span>
                      <h4 className="text-sm font-bold text-white mt-1">Lashara</h4>
                      <p className="text-[10px] text-muted-soft line-clamp-1">"I was hoping you&apos;d stop by today..."</p>
                    </div>
                  </div>

                  {/* Quick Action Button */}
                  <div className="w-full py-2.5 rounded-xl bg-gradient-to-r from-primary to-accent-violet text-center text-xs font-bold text-white shadow-md">
                    Open Chat
                  </div>
                </div>

                {/* Bottom Navigation Mockup */}
                <div className="p-3 bg-surface-card/90 border-t border-white/10 flex items-center justify-around text-muted-soft text-[10px]">
                  <div className="flex flex-col items-center gap-0.5 text-primary">
                    <Star className="w-4 h-4 fill-primary" />
                    <span>Discover</span>
                  </div>
                  <div className="flex flex-col items-center gap-0.5">
                    <MessageSquare className="w-4 h-4" />
                    <span>Chats</span>
                  </div>
                  <div className="flex flex-col items-center gap-0.5">
                    <Zap className="w-4 h-4" />
                    <span>VIP</span>
                  </div>
                </div>

              </div>
            </div>
          </div>

        </div>
      </div>
    </section>
  );
}
