"use client";

import { useState } from "react";
import Image from "next/image";
import { MessageSquare, Sparkles, Heart, Volume2, ArrowRight } from "lucide-react";
import { SHOWCASE_CHARACTERS, LandingCharacter } from "@/data/characters";
import { APP_CONFIG } from "@/lib/config";

const CATEGORY_TABS = [
  "All",
  "Childhood Friend",
  "Tsundere",
  "Romance",
  "Sci-Fi",
  "Gaming",
  "Life Coach",
];

export default function CharacterShowcase() {
  const [activeCategory, setActiveCategory] = useState("All");

  const filteredCharacters =
    activeCategory === "All"
      ? SHOWCASE_CHARACTERS
      : SHOWCASE_CHARACTERS.filter((c) => c.category === activeCategory);

  return (
    <section id="characters" className="py-24 relative bg-surface-base border-t border-white/5">
      {/* Background ambient lighting */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[500px] bg-primary/5 rounded-full blur-[160px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-12">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Character Roster</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            Find your kind of connection.
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Different personalities. Different stories. One place to find someone you'll want to talk to.
          </p>

          {/* Category Filter Chips */}
          <div className="flex items-center justify-center gap-2 flex-wrap pt-4">
            {CATEGORY_TABS.map((cat) => {
              const isActive = activeCategory === cat;
              return (
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`px-4 py-2 rounded-full text-xs font-semibold transition-all cursor-pointer ${
                    isActive
                      ? "bg-primary text-white shadow-md shadow-primary/30 scale-105"
                      : "bg-surface-card text-muted hover:text-white hover:bg-surface-elevated border border-white/5"
                  }`}
                >
                  {cat}
                </button>
              );
            })}
          </div>
        </div>

        {/* Character Card Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {filteredCharacters.map((character) => (
            <div
              key={character.id}
              className="group relative rounded-3xl bg-surface-card border border-white/10 hover:border-primary/40 overflow-hidden transition-all duration-300 hover:-translate-y-1.5 hover:shadow-2xl hover:shadow-primary/10 flex flex-col justify-between"
            >
              {/* Top Image Section */}
              <div className="relative h-64 sm:h-72 w-full overflow-hidden bg-[#0A0912]">
                <Image
                  src={character.avatarUrl}
                  alt={character.name}
                  fill
                  sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
                  className="object-cover object-top group-hover:scale-105 transition-transform duration-500"
                />
                
                {/* Vignette Overlay */}
                <div className="absolute inset-0 bg-gradient-to-t from-surface-card via-surface-card/30 to-transparent" />

                {/* Top Badges */}
                <div className="absolute top-3.5 left-3.5 right-3.5 flex items-center justify-between">
                  <span
                    className="px-3 py-1 rounded-full text-[11px] font-bold text-white shadow-md backdrop-blur-md"
                    style={{ backgroundColor: `${character.accentColor}cc` }}
                  >
                    {character.category}
                  </span>

                  <span className="px-2.5 py-1 rounded-full bg-black/60 backdrop-blur-md text-[10px] text-white/90 border border-white/10 flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                    <span>Active</span>
                  </span>
                </div>

                {/* Relationship Tag Overlay */}
                <div className="absolute bottom-3 left-4">
                  <span className="text-xs font-semibold text-white/90 bg-black/40 backdrop-blur-md px-2.5 py-1 rounded-lg border border-white/10">
                    {character.relationshipStatus}
                  </span>
                </div>
              </div>

              {/* Card Body Info */}
              <div className="p-6 space-y-4 flex-1 flex flex-col justify-between">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="font-display text-xl font-bold text-white group-hover:text-primary transition-colors">
                      {character.name}
                    </h3>
                    <div className="flex items-center gap-1 text-[11px] text-muted-soft">
                      <Volume2 className="w-3.5 h-3.5 text-accent-violet" />
                      <span>{character.voiceStyle}</span>
                    </div>
                  </div>

                  <p className="text-xs text-primary-light font-medium italic">
                    "{character.tagline}"
                  </p>

                  <p className="text-xs text-muted leading-relaxed line-clamp-3">
                    {character.description}
                  </p>
                </div>

                {/* Personality Tags */}
                <div className="pt-2 border-t border-white/5 space-y-4">
                  <div className="flex flex-wrap gap-1.5">
                    {character.personalityTags.map((tag) => (
                      <span
                        key={tag}
                        className="px-2.5 py-1 rounded-lg text-[10px] font-medium bg-white/5 text-muted-soft border border-white/5"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>

                  {/* Direct Chat CTA */}
                  <a
                    href={APP_CONFIG.playStoreUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="w-full py-3 rounded-xl bg-surface-elevated hover:bg-primary text-white text-xs font-semibold border border-white/10 hover:border-transparent transition-all flex items-center justify-center gap-2 group/btn shadow-xs"
                  >
                    <MessageSquare className="w-3.5 h-3.5 text-primary group-hover/btn:text-white transition-colors" />
                    <span>Get App to Chat</span>
                    <ArrowRight className="w-3.5 h-3.5 opacity-0 group-hover/btn:opacity-100 group-hover/btn:translate-x-0.5 transition-all" />
                  </a>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
