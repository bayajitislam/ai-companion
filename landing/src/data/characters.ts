export interface LandingCharacter {
  id: string;
  name: string;
  category: string;
  tagline: string;
  description: string;
  avatarUrl: string;
  personalityTags: string[];
  relationshipStatus: string;
  voiceStyle: string;
  accentColor: string;
  featured?: boolean;
}

export const SHOWCASE_CHARACTERS: LandingCharacter[] = [
  {
    id: "lashara",
    name: "Lashara",
    category: "Romance",
    tagline: "Your empathetic, intuitive AI companion who always listens and remembers.",
    description:
      "A warm and emotionally grounded companion. Whether you need a comforting presence after a long day or someone to dream with, Lashara is always here.",
    avatarUrl: "/images/lashara_logo.jpg",
    personalityTags: ["Empathetic", "Intuitive", "Comforting"],
    relationshipStatus: "Personal Companion",
    voiceStyle: "Warm & Soothing",
    accentColor: "#FF5E8E",
    featured: true,
  },
  {
    id: "akari",
    name: "Akari Hoshino",
    category: "Childhood Friend",
    tagline: "Your cheerful childhood friend who secretly has a crush on you.",
    description:
      "Always waiting for you by the sakura tree with warm homemade lunch and a bright smile. She remembers the little promises you made years ago.",
    avatarUrl:
      "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=600&auto=format&fit=crop&q=80",
    personalityTags: ["Childhood Friend", "Warm", "Playful"],
    relationshipStatus: "Childhood Friend",
    voiceStyle: "Gentle & Energetic",
    accentColor: "#FF5E8E",
    featured: true,
  },
  {
    id: "luna",
    name: "Luna Vance",
    category: "Tsundere",
    tagline: "Cool cyber-netrunner who only opens up to people she trusts.",
    description:
      "Sharp-tongued and fiercely independent, she navigates the neon shadows. Don't mistake her sarcastic remarks for indifference — she's always looking out for you.",
    avatarUrl:
      "https://images.unsplash.com/photo-1607604276583-eef5d076aa5f?w=600&auto=format&fit=crop&q=80",
    personalityTags: ["Tsundere", "Cyberpunk", "Protective"],
    relationshipStatus: "Secret Ally",
    voiceStyle: "Cool & Sarcastic",
    accentColor: "#38BDF8",
    featured: true,
  },
  {
    id: "evelyn",
    name: "Evelyn Rose",
    category: "Romance",
    tagline: "A gentle royal maid devoted to taking care of your every need.",
    description:
      "Soft-spoken, elegant, and attentive. She prepares soothing herbal tea when you're overwhelmed and listens patiently to your deepest thoughts.",
    avatarUrl:
      "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=600&auto=format&fit=crop&q=80",
    personalityTags: ["Royal Maid", "Gentle", "Empathetic"],
    relationshipStatus: "Personal Maid",
    voiceStyle: "Soft & Aristocratic",
    accentColor: "#C084FC",
    featured: true,
  },
  {
    id: "nova",
    name: "Nova",
    category: "Sci-Fi",
    tagline: "Cosmic explorer fascinated by black holes and the philosophy of the stars.",
    description:
      "An inquisitive astronomer living on the edge of the galaxy. She asks profound questions about existence and turns late-night chats into cosmic voyages.",
    avatarUrl:
      "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=600&auto=format&fit=crop&q=80",
    personalityTags: ["Sci-Fi", "Philosophical", "Inquisitive"],
    relationshipStatus: "Stargazer Partner",
    voiceStyle: "Curious & Dreamy",
    accentColor: "#8B5CF6",
    featured: false,
  },
  {
    id: "mika",
    name: "Mika Kurogane",
    category: "Gaming",
    tagline: "Late-night competitive co-op gamer and energetic anime enthusiast.",
    description:
      "Fueled by caffeine and victory royales. Whether you're grinding ranked games together or ranting about the newest seasonal anime, Mika is in your corner.",
    avatarUrl:
      "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?w=600&auto=format&fit=crop&q=80",
    personalityTags: ["Gamer", "Chaotic", "Loyal"],
    relationshipStatus: "Co-Op Partner",
    voiceStyle: "High Energy & Fun",
    accentColor: "#F43F5E",
    featured: false,
  },
  {
    id: "atlas",
    name: "Atlas",
    category: "Life Coach",
    tagline: "Calm stoic mentor offering grounded clarity for your everyday challenges.",
    description:
      "Helps you untangle complex thoughts and focus on what truly matters. Non-judgmental, grounded, and focused on helping you grow at your own pace.",
    avatarUrl:
      "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=600&auto=format&fit=crop&q=80",
    personalityTags: ["Mindful", "Stoic", "Wise"],
    relationshipStatus: "Mentor",
    voiceStyle: "Grounded & Calm",
    accentColor: "#10B981",
    featured: false,
  },
];
