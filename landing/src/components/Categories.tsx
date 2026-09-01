"use client";

import { useState, useEffect } from "react";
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
import { getCharacterCategories } from "@/lib/api";

const ICON_MAP: Record<string, any> = {
  "Childhood Friend": HeartHandshake,
  "Tsundere": Flame,
  "Yandere": Eye,
  "Romance": Heart,
  "Sci-Fi": Cpu,
  "Gaming": Gamepad2,
  "Fantasy": Wand2,
  "Life Coach": Compass,
  "Popular": Sparkles,
};

const COLOR_MAP: Record<string, string> = {
  "Childhood Friend": "#FF5E8E",
  "Tsundere": "#F97316",
  "Yandere": "#EC4899",
  "Romance": "#C084FC",
  "Sci-Fi": "#38BDF8",
  "Gaming": "#8B5CF6",
  "Fantasy": "#A855F7",
  "Life Coach": "#10B981",
  "Popular": "#F59E0B",
};

export default function Categories() {
  const [categories, setCategories] = useState<string[]>([]);

  useEffect(() => {
    async function load() {
      const cats = await getCharacterCategories();
      // Filter out "All" for category card grid
      setCategories(cats.filter((c) => c !== "All"));
    }
    load();
  }, []);

  if (categories.length === 0) {
    return null;
  }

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

        {/* Dynamic Categories Matrix Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {categories.map((catName) => {
            const Icon = ICON_MAP[catName] || Sparkles;
            const color = COLOR_MAP[catName] || "#FF5E8E";

            return (
              <a
                key={catName}
                href="#characters"
                className="group relative rounded-2xl bg-surface-card/60 hover:bg-surface-elevated/80 border border-white/10 hover:border-primary/40 p-6 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-primary/5 flex flex-col justify-between cursor-pointer"
              >
                <div className="space-y-4">
                  {/* Icon & Badge Row */}
                  <div className="flex items-center justify-between">
                    <div
                      className="w-10 h-10 rounded-xl flex items-center justify-center text-white shadow-md group-hover:scale-110 transition-transform"
                      style={{ backgroundColor: `${color}25`, color: color }}
                    >
                      <Icon className="w-5 h-5" />
                    </div>

                    <span
                      className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold border"
                      style={{
                        borderColor: `${color}40`,
                        color: color,
                        backgroundColor: `${color}10`,
                      }}
                    >
                      Active Archetype
                    </span>
                  </div>

                  {/* Title */}
                  <div>
                    <h3 className="font-display text-lg font-bold text-white group-hover:text-primary transition-colors flex items-center gap-1">
                      <span>{catName}</span>
                      <ArrowUpRight className="w-4 h-4 opacity-0 group-hover:opacity-100 transition-opacity text-primary" />
                    </h3>
                    <p className="text-xs text-muted leading-relaxed mt-1">
                      Explore live {catName.toLowerCase()} companions available on Lashara.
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
