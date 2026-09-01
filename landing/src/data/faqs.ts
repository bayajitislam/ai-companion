export interface FAQItem {
  question: string;
  answer: string;
  category: "General" | "Privacy" | "Pricing" | "Mobile";
}

export const FAQS: FAQItem[] = [
  {
    question: "What is Lashara?",
    answer:
      "Lashara is a character-driven AI companion platform where you discover and chat with AI characters who have distinct personalities, stories, and expressive emotional dialogue.",
    category: "General",
  },
  {
    question: "Are the characters real people or AI?",
    answer:
      "All characters on Lashara are powered by advanced AI models hosted securely on our servers. They are engineered to provide engaging, supportive, and immersive roleplay conversations.",
    category: "General",
  },
  {
    question: "Can I try Lashara for free?",
    answer:
      "Yes! Every free account receives 50 free messages every day. You can also watch rewarded video energy grants to earn up to +15 bonus messages per day without paying anything.",
    category: "Pricing",
  },
  {
    question: "What does the VIP membership offer?",
    answer:
      "VIP subscribers unlock a massive 10x usage boost compared to the free tier, ultra-fast streaming generation priority, zero third-party ads, memory context retention, and early access to newly released featured companions.",
    category: "Pricing",
  },
  {
    question: "Are my conversations private?",
    answer:
      "Yes. Your chats and personal account data are protected with strict AES-256 server-side encryption and JWT authenticated token barriers. Your messages are never shared publicly or sold to advertisers.",
    category: "Privacy",
  },
  {
    question: "Is Lashara available on Android and Mobile?",
    answer:
      "Yes! Lashara is available as a native Android application on Google Play (com.lashara.ai) and accessible directly through modern mobile and desktop web browsers.",
    category: "Mobile",
  },
];
