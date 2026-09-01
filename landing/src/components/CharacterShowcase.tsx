"use client";

import { useState, useEffect } from "react";
import Image from "next/image";
import { MessageSquare, Sparkles, Volume2, ArrowRight, X, Download, RefreshCw, ChevronDown } from "lucide-react";
import { getCharacterCategories, getPublicCharacters, ApiCharacter } from "@/lib/api";
import { APP_CONFIG } from "@/lib/config";

// Detect animated GIF avatars
const isGifMedia = (url?: string): boolean => {
  if (!url) return false;
  const lower = url.toLowerCase();
  return lower.includes(".gif") || lower.includes("giphy.com") || lower.includes("tenor.com") || lower.includes("media.giphy");
};

// Clean up raw greeting template variables like {user_name}
const formatGreeting = (text?: string): string => {
  if (!text) return "";
  return text
    .replace(/\{user_name\}|\{user\}|\{username\}|\{player\}|\{name\}/gi, "friend")
    .replace(/\s+/g, " ")
    .trim();
};

export default function CharacterShowcase() {
  const [categories, setCategories] = useState<string[]>(["All"]);
  const [activeCategory, setActiveCategory] = useState("All");
  const [characters, setCharacters] = useState<ApiCharacter[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [selectedChar, setSelectedChar] = useState<ApiCharacter | null>(null);

  // 1. Fetch live categories from backend
  useEffect(() => {
    async function loadCategories() {
      const cats = await getCharacterCategories();
      if (cats && cats.length > 0) {
        setCategories(cats);
      }
    }
    loadCategories();
  }, []);

  // 2. Fetch live characters from backend
  const fetchCharacters = async (category: string) => {
    setLoading(true);
    const res = await getPublicCharacters({ limit: 10, category });
    setCharacters(res.items);
    setNextCursor(res.next_cursor || null);
    setHasMore(Boolean(res.has_more));
    setLoading(false);
  };

  useEffect(() => {
    fetchCharacters(activeCategory);
  }, [activeCategory]);

  const handleLoadMore = async () => {
    if (loadingMore || !nextCursor) return;
    setLoadingMore(true);

    const res = await getPublicCharacters({
      limit: 10,
      category: activeCategory,
      cursor: nextCursor,
    });

    setCharacters((prev) => [...prev, ...res.items]);
    setNextCursor(res.next_cursor || null);
    setHasMore(Boolean(res.has_more));
    setLoadingMore(false);
  };

  return (
    <section id="characters" className="py-24 relative bg-surface-base border-t border-white/5 overflow-hidden">
      {/* Background ambient lighting */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[850px] h-[550px] bg-primary/8 rounded-full blur-[170px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-12">
          <div className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI Companion Roster</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            Find your kind of connection.
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Explore live AI companions with unique personalities and voice styles. Tap any card to preview.
          </p>

          {/* Dynamic Backend Category Filter Chips */}
          <div className="flex items-center justify-center gap-2 flex-wrap pt-4">
            {categories.map((cat) => {
              const isActive = activeCategory === cat;
              return (
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`px-4 py-2 rounded-full text-xs font-bold transition-all cursor-pointer ${
                    isActive
                      ? "bg-gradient-to-r from-primary to-accent-violet text-white shadow-lg shadow-primary/25 scale-105"
                      : "bg-surface-card text-muted hover:text-white hover:bg-surface-elevated border border-white/5"
                  }`}
                >
                  {cat}
                </button>
              );
            })}
          </div>
        </div>

        {/* Loading Shimmer Skeletons */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div
                key={i}
                className="rounded-3xl bg-surface-card/70 border border-white/10 p-4 space-y-4 animate-pulse overflow-hidden"
              >
                <div className="h-72 rounded-2xl bg-surface-elevated/60" />
                <div className="space-y-3 p-2">
                  <div className="h-5 w-36 bg-surface-elevated rounded-md" />
                  <div className="h-3.5 w-48 bg-surface-elevated/50 rounded" />
                  <div className="h-10 w-full bg-surface-elevated/30 rounded-xl" />
                </div>
              </div>
            ))}
          </div>
        ) : characters.length === 0 ? (
          /* Clean Empty State */
          <div className="text-center py-16 px-4 max-w-md mx-auto rounded-3xl bg-surface-card border border-white/10 space-y-4">
            <Sparkles className="w-8 h-8 text-primary mx-auto opacity-70" />
            <h3 className="text-lg font-bold text-white">No companions found</h3>
            <p className="text-xs text-muted">
              There are currently no active public characters in the "{activeCategory}" category.
            </p>
            <button
              onClick={() => setActiveCategory("All")}
              className="px-5 py-2.5 rounded-xl bg-surface-elevated text-xs font-semibold text-white border border-white/10 hover:border-primary/50 transition-all cursor-pointer"
            >
              View All Characters
            </button>
          </div>
        ) : (
          /* Live Backend Character Cards Grid */
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {characters.map((character) => {
              const avatarUrl = character.avatar_url || "/images/lashara_logo.jpg";
              const hasGif = isGifMedia(avatarUrl);
              const accentColor = character.accent_color || "#FF5E8E";
              const category = character.category || "General";
              const relationship = character.relationship_status || "Companion";
              const tagline = character.tagline || character.title || "Your devoted AI companion.";
              const personalityTags = Array.isArray(character.personality_tags) ? character.personality_tags : [];

              return (
                <div
                  key={character.id}
                  onClick={() => setSelectedChar(character)}
                  className="group relative rounded-3xl bg-surface-card/85 border border-white/10 hover:border-primary/50 overflow-hidden transition-all duration-500 hover:-translate-y-2 hover:shadow-2xl hover:shadow-primary/20 flex flex-col justify-between cursor-pointer backdrop-blur-xl"
                >
                  {/* Top Avatar Media Container */}
                  <div className="relative h-72 sm:h-80 w-full overflow-hidden bg-[#0A0912]">
                    <Image
                      src={avatarUrl}
                      alt={character.name}
                      fill
                      unoptimized={hasGif}
                      sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
                      className="object-cover object-top group-hover:scale-105 transition-transform duration-700"
                    />
                    
                    {/* Vignette Overlay Gradients */}
                    <div className="absolute inset-0 bg-gradient-to-t from-surface-card via-transparent to-black/30" />

                    {/* Top Badges */}
                    <div className="absolute top-3.5 left-3.5 right-3.5 flex items-center justify-between pointer-events-none">
                      <span
                        className="px-3 py-1 rounded-full text-[11px] font-bold text-white shadow-lg backdrop-blur-md border border-white/15"
                        style={{ backgroundColor: `${accentColor}dd` }}
                      >
                        {category}
                      </span>

                      <div className="flex items-center gap-1.5">
                        {hasGif && (
                          <span className="px-2 py-0.5 rounded-full bg-primary/80 backdrop-blur-md text-[9px] font-black tracking-wider uppercase text-white border border-white/20">
                            GIF
                          </span>
                        )}
                        <span className="px-2.5 py-1 rounded-full bg-black/60 backdrop-blur-md text-[10px] text-white/90 border border-white/15 flex items-center gap-1.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                          <span>Active</span>
                        </span>
                      </div>
                    </div>

                    {/* Relationship Pill */}
                    <div className="absolute bottom-3 left-4">
                      <span className="text-xs font-semibold text-white/90 bg-black/60 backdrop-blur-md px-3 py-1 rounded-xl border border-white/15 shadow-sm">
                        {relationship}
                      </span>
                    </div>
                  </div>

                  {/* Card Body Info */}
                  <div className="p-6 space-y-4 flex-1 flex flex-col justify-between">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <h3 className="font-display text-xl font-bold text-white group-hover:text-primary transition-colors tracking-tight">
                          {character.name}
                        </h3>
                        {/* Voice waveform icon */}
                        <div className="flex items-center gap-1.5 text-[11px] text-muted-soft bg-white/5 px-2.5 py-1 rounded-lg border border-white/5">
                          <Volume2 className="w-3.5 h-3.5 text-accent-violet group-hover:animate-pulse" />
                          <span className="font-medium">{category}</span>
                        </div>
                      </div>

                      <p className="text-xs text-primary-light font-medium italic line-clamp-1">
                        "{tagline}"
                      </p>

                      <p className="text-xs text-muted leading-relaxed line-clamp-2">
                        {character.description || "An empathetic AI character ready for heartfelt conversations."}
                      </p>
                    </div>

                    {/* Personality Tags */}
                    <div className="pt-3 border-t border-white/5 space-y-4">
                      {personalityTags.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {personalityTags.slice(0, 3).map((tag) => (
                            <span
                              key={tag}
                              className="px-2.5 py-1 rounded-lg text-[10px] font-medium bg-white/5 text-muted-soft border border-white/5"
                            >
                              #{tag}
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Direct Preview Action Button */}
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedChar(character);
                        }}
                        className="w-full py-3 rounded-2xl bg-surface-elevated hover:bg-gradient-to-r hover:from-primary hover:to-accent-violet text-white text-xs font-bold border border-white/10 hover:border-transparent transition-all flex items-center justify-center gap-2 group/btn shadow-md cursor-pointer"
                      >
                        <MessageSquare className="w-3.5 h-3.5 text-primary group-hover/btn:text-white transition-colors" />
                        <span>View Profile & Bio</span>
                        <ArrowRight className="w-3.5 h-3.5 group-hover/btn:translate-x-1 transition-transform" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Dynamic "See All Characters" Action Button */}
        {hasMore && (
          <div className="mt-14 text-center">
            <button
              onClick={handleLoadMore}
              disabled={loadingMore}
              className="inline-flex items-center gap-2 px-8 py-4 rounded-full bg-surface-card hover:bg-surface-elevated hover:border-primary/50 text-white text-xs sm:text-sm font-bold border border-white/15 shadow-xl transition-all hover:scale-105 active:scale-95 cursor-pointer disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 text-primary ${loadingMore ? "animate-spin" : ""}`} />
              <span>{loadingMore ? "Loading More Characters..." : "See All Characters & Roster"}</span>
              <ChevronDown className="w-4 h-4 text-muted-soft" />
            </button>
          </div>
        )}
      </div>

      {/* ─── Profile & Greeting Modal ─── */}
      {selectedChar && (
        <div 
          onClick={() => setSelectedChar(null)}
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-md animate-in fade-in"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="relative w-full max-w-lg rounded-3xl bg-[#110F1D] border border-white/15 p-6 sm:p-8 space-y-6 shadow-2xl shadow-black/90 overflow-hidden max-h-[90vh] overflow-y-auto"
          >
            {/* Modal Close Button */}
            <button
              onClick={() => setSelectedChar(null)}
              className="absolute top-4 right-4 p-2 rounded-full bg-white/10 hover:bg-white/20 text-white transition-all cursor-pointer z-10"
            >
              <X className="w-4 h-4" />
            </button>

            {/* Header Persona Row */}
            <div className="flex items-center gap-4">
              <div className="relative w-20 h-20 sm:w-24 sm:h-24 rounded-2xl overflow-hidden border-2 border-primary/50 flex-shrink-0 bg-surface-base shadow-xl">
                <Image
                  src={selectedChar.avatar_url || "/images/lashara_logo.jpg"}
                  alt={selectedChar.name}
                  fill
                  unoptimized={isGifMedia(selectedChar.avatar_url)}
                  className="object-cover"
                />
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-xl font-bold text-white font-display">
                    {selectedChar.name}
                  </h3>
                  <span
                    className="px-2.5 py-0.5 rounded-full text-[10px] font-bold text-white shadow-sm"
                    style={{ backgroundColor: `${selectedChar.accent_color || "#FF5E8E"}cc` }}
                  >
                    {selectedChar.category || "General"}
                  </span>
                </div>
                <p className="text-xs text-primary-light italic font-medium">
                  "{selectedChar.tagline || selectedChar.title || "Your devoted AI companion."}"
                </p>
                <div className="flex items-center gap-2 text-[11px] text-muted">
                  <Volume2 className="w-3.5 h-3.5 text-accent-violet" />
                  <span>Category: {selectedChar.category || "General"}</span>
                </div>
              </div>
            </div>

            {/* Backstory & Personality Bio */}
            <div className="space-y-2 p-4 rounded-2xl bg-surface-elevated/60 border border-white/5">
              <span className="text-[10px] uppercase font-bold text-muted-soft tracking-wider">
                Companion Bio & Story
              </span>
              <p className="text-xs text-white/90 leading-relaxed">
                {selectedChar.description || "An empathetic companion crafted to listen, support, and share unforgettable roleplay stories with you."}
              </p>
            </div>

            {/* Greeting preview if available */}
            {selectedChar.greeting && (
              <div className="space-y-2 p-4 rounded-2xl bg-primary/10 border border-primary/20">
                <span className="text-[10px] uppercase font-bold text-primary tracking-wider">
                  Initial Greeting Preview
                </span>
                <p className="text-xs text-white/90 italic leading-relaxed">
                  "{formatGreeting(selectedChar.greeting)}"
                </p>
              </div>
            )}

            {/* Personality Tags */}
            {Array.isArray(selectedChar.personality_tags) && selectedChar.personality_tags.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {selectedChar.personality_tags.map((tag) => (
                  <span
                    key={tag}
                    className="px-3 py-1 rounded-full text-[11px] font-medium bg-primary/10 text-primary-light border border-primary/20"
                  >
                    #{tag}
                  </span>
                ))}
              </div>
            )}

            {/* Download App to Chat CTA */}
            <div className="space-y-2 pt-2 border-t border-white/10">
              <a
                href={APP_CONFIG.playStoreUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="w-full py-4 rounded-2xl bg-gradient-to-r from-primary via-primary-hover to-accent-violet text-white text-xs sm:text-sm font-bold shadow-xl shadow-primary/30 hover:scale-[1.02] transition-all text-center flex items-center justify-center gap-2"
              >
                <Download className="w-4 h-4" />
                <span>Download App to Chat with {selectedChar.name}</span>
                <ArrowRight className="w-4 h-4" />
              </a>
              <p className="text-[11px] text-center text-muted-dark">
                Free download on Google Play • Includes 50 free daily messages
              </p>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
