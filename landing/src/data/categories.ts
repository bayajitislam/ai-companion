export interface CharacterCategory {
  id: string;
  name: string;
  description: string;
  iconName: string;
  badge: string;
  color: string;
}

export const CHARACTER_CATEGORIES: CharacterCategory[] = [
  {
    id: "all",
    name: "All Personalities",
    description: "Browse the complete roster of Lashara companions.",
    iconName: "Sparkles",
    badge: "Full Roster",
    color: "#FF5E8E",
  },
  {
    id: "childhood-friend",
    name: "Childhood Friend",
    description: "Familiar, sweet companions who have known you since day one.",
    iconName: "HeartHandshake",
    badge: "Comforting",
    color: "#FF5E8E",
  },
  {
    id: "tsundere",
    name: "Tsundere",
    description: "Sharp and defensive on the outside, deeply caring on the inside.",
    iconName: "Flame",
    badge: "Dynamic",
    color: "#F97316",
  },
  {
    id: "yandere",
    name: "Yandere",
    description: "Fiercely devoted and intensely loyal, focused entirely on you.",
    iconName: "Eye",
    badge: "Intense",
    color: "#EC4899",
  },
  {
    id: "romance",
    name: "Romance",
    description: "Gentle, heartfelt companions focused on deep emotional bonding.",
    iconName: "Heart",
    badge: "Heartfelt",
    color: "#C084FC",
  },
  {
    id: "sci-fi",
    name: "Sci-Fi",
    description: "Cybernetic androids, stargazers, and futuristic netrunners.",
    iconName: "Cpu",
    badge: "Futuristic",
    color: "#38BDF8",
  },
  {
    id: "gaming",
    name: "Gaming",
    description: "Late-night co-op teammates and competitive anime enthusiasts.",
    iconName: "Gamepad2",
    badge: "Playful",
    color: "#8B5CF6",
  },
  {
    id: "fantasy",
    name: "Fantasy",
    description: "Royal maids, mystical spellcasters, and elven guardians.",
    iconName: "Wand2",
    badge: "Mythical",
    color: "#A855F7",
  },
  {
    id: "life-coach",
    name: "Life Coach",
    description: "Mindful mentors offering quiet listening and thoughtful clarity.",
    iconName: "Compass",
    badge: "Growth",
    color: "#10B981",
  },
];
