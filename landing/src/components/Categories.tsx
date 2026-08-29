import {
  HeartHandshake,
  Flame,
  Eye,
  Heart,
  Cpu,
  Gamepad2,
  Wand2,
  Compass,
  Sparkles,
  ArrowUpRight,
} from "lucide-react";
import { CHARACTER_CATEGORIES } from "@/data/categories";

const ICON_MAP: Record<string, any> = {
  HeartHandshake,
  Flame,
  Eye,
  Heart,
  Cpu,
  Gamepad2,
  Wand2,
  Compass,
  Sparkles,
};

export default function Categories() {
  const displayCategories = CHARACTER_CATEGORIES.filter((c) => c.id !== "all");

  return (
    <section id="categories" className="py-24 relative bg-[#07070D] overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-16">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Companion Archetypes</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            Who are you in the mood to talk to?
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Find the right personality for your current headspace — from playful banter to deep late-night comfort.
          </p>
        </div>

        {/* Categories Matrix Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {displayCategories.map((cat) => {
            const Icon = ICON_MAP[cat.iconName] || Sparkles;
            return (
              <a
                key={cat.id}
                href="#characters"
                className="group relative rounded-2xl bg-surface-card/60 hover:bg-surface-elevated/80 border border-white/10 hover:border-primary/40 p-6 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-primary/5 flex flex-col justify-between"
              >
                <div className="space-y-4">
                  {/* Icon & Badge Row */}
                  <div className="flex items-center justify-between">
                    <div
                      className="w-10 h-10 rounded-xl flex items-center justify-center text-white shadow-md group-hover:scale-110 transition-transform"
                      style={{ backgroundColor: `${cat.color}25`, color: cat.color }}
                    >
                      <Icon className="w-5 h-5" />
                    </div>

                    <span
                      className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold border"
                      style={{
                        borderColor: `${cat.color}40`,
                        color: cat.color,
                        backgroundColor: `${cat.color}10`,
                      }}
                    >
                      {cat.badge}
                    </span>
                  </div>

                  {/* Title & Desc */}
                  <div>
                    <h3 className="font-display text-lg font-bold text-white group-hover:text-primary transition-colors flex items-center gap-1">
                      <span>{cat.name}</span>
                      <ArrowUpRight className="w-4 h-4 opacity-0 group-hover:opacity-100 transition-opacity text-primary" />
                    </h3>
                    <p className="text-xs text-muted leading-relaxed mt-1">
                      {cat.description}
                    </p>
                  </div>
                </div>
              </a>
            );
          })}
        </div>
      </div>
    </section>
  );
}
