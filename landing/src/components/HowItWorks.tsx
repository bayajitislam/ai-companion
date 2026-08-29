import { UserCheck, MessageSquarePlus, Sparkles, ArrowRight } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

const STEPS = [
  {
    step: "01",
    title: "Choose Your Companion",
    subtitle: "Find a personality that matches your mood.",
    description:
      "Explore diverse character profiles, backstory intros, voice styles, and conversational dynamics to find someone who clicks with you.",
    icon: UserCheck,
    color: "from-primary to-rose-400",
  },
  {
    step: "02",
    title: "Start Talking",
    subtitle: "Say hello and see where the conversation goes.",
    description:
      "Jump straight into dynamic roleplay with zero complicated prompts. Experience fast token-streaming responses and expressive emotional dialogue.",
    icon: MessageSquarePlus,
    color: "from-accent-violet to-purple-400",
  },
  {
    step: "03",
    title: "Keep The Story Going",
    subtitle: "Return whenever you want to continue.",
    description:
      "Your conversation history stays intact across sessions. Pick up right where you left off, share your day, and build a lasting bond.",
    icon: Sparkles,
    color: "from-accent-cyan to-blue-400",
  },
];

export default function HowItWorks() {
  return (
    <section id="how-it-works" className="py-24 relative bg-surface-base border-t border-white/5 overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-16">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-accent-violet/10 border border-accent-violet/20 text-xs font-semibold text-accent-violetLight">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Simple Onboarding</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            Three steps. One new connection.
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Getting started with Lashara takes less than a minute — no complicated setup or prompt engineering required.
          </p>
        </div>

        {/* 3 Step Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative">
          {STEPS.map((item, idx) => {
            const Icon = item.icon;
            return (
              <div
                key={item.step}
                className="relative rounded-3xl bg-surface-card border border-white/10 p-8 space-y-5 hover:border-primary/40 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-primary/5 flex flex-col justify-between"
              >
                {/* Step Number Top Badge */}
                <div className="flex items-center justify-between">
                  <div className={`w-12 h-12 rounded-2xl bg-gradient-to-tr ${item.color} flex items-center justify-center text-white shadow-lg`}>
                    <Icon className="w-6 h-6" />
                  </div>
                  <span className="font-display text-2xl font-black text-white/20">
                    {item.step}
                  </span>
                </div>

                {/* Content */}
                <div className="space-y-2">
                  <h3 className="font-display text-xl font-bold text-white">
                    {item.title}
                  </h3>
                  <p className="text-xs font-semibold text-primary-light">
                    {item.subtitle}
                  </p>
                  <p className="text-xs sm:text-sm text-muted leading-relaxed pt-1">
                    {item.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Bottom Action Trigger */}
        <div className="mt-14 text-center">
          <a
            href={APP_CONFIG.playStoreUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 px-8 py-3.5 rounded-full bg-gradient-to-r from-primary to-accent-violet text-white text-xs font-bold shadow-lg shadow-primary/25 hover:shadow-primary/40 hover:scale-105 transition-all"
          >
            <span>Download on Google Play</span>
            <ArrowRight className="w-4 h-4" />
          </a>
        </div>
      </div>
    </section>
  );
}
