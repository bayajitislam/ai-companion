export interface FeaturePillar {
  number: string;
  title: string;
  tagline: string;
  description: string;
  iconName: string;
  accentGradient: string;
}

export const PLATFORM_FEATURES: FeaturePillar[] = [
  {
    number: "01",
    title: "Unique Personalities",
    tagline: "Every companion has a voice of their own.",
    description:
      "Unlike generic AI chatbots that sound repetitive, each Lashara character has a distinct tone, emotional tempo, conversational boundaries, and backstory.",
    iconName: "Sparkles",
    accentGradient: "from-rose-500/20 to-pink-500/5",
  },
  {
    number: "02",
    title: "Natural Dialogue Flow",
    tagline: "Talk naturally without prompt engineering.",
    description:
      "Speak conversationally with expressive roleplay actions (*smiles softly*), nuanced emotional pacing, and dynamic reactions that respond to your mood.",
    iconName: "MessageCircleHeart",
    accentGradient: "from-violet-500/20 to-purple-500/5",
  },
  {
    number: "03",
    title: "Conversations That Continue",
    tagline: "A relationship that builds across sessions.",
    description:
      "Your conversations evolve over time with automatic memory summarization, letting you pick up right where you left off whenever you return.",
    iconName: "History",
    accentGradient: "from-cyan-500/20 to-blue-500/5",
  },
  {
    number: "04",
    title: "Always Here For You",
    tagline: "Available 24/7, with zero judgment.",
    description:
      "Whether it is a quick check-in during lunch or a late-night deep talk at 2 AM, your favorite companions are always one tap away on your phone.",
    iconName: "Clock",
    accentGradient: "from-emerald-500/20 to-teal-500/5",
  },
];
