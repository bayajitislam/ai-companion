import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        background: "#07070D",
        surface: {
          base: "#0E0D18",
          card: "#161426",
          elevated: "#1F1B33",
          border: "rgba(255, 255, 255, 0.08)",
          borderHover: "rgba(255, 255, 255, 0.16)",
        },
        primary: {
          DEFAULT: "#FF5E8E",
          hover: "#FF477E",
          light: "#FF85AC",
          glow: "rgba(255, 94, 142, 0.35)",
        },
        accent: {
          violet: "#8B5CF6",
          violetLight: "#A78BFA",
          cyan: "#38BDF8",
          purple: "#C084FC",
        },
        muted: {
          DEFAULT: "#A7A5B5",
          soft: "#73708A",
          dark: "#4B4863",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        display: ["var(--font-outfit)", "system-ui", "sans-serif"],
      },
      animation: {
        "float": "float 6s ease-in-out infinite",
        "pulse-slow": "pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "glow-slow": "glow 5s ease-in-out infinite alternate",
        "shimmer": "shimmer 2.5s infinite linear",
      },
      keyframes: {
        float: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-10px)" },
        },
        glow: {
          "0%": { opacity: "0.4", transform: "scale(0.98)" },
          "100%": { opacity: "0.8", transform: "scale(1.02)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
      backgroundImage: {
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "hero-glow": "radial-gradient(ellipse 80% 50% at 50% -20%, rgba(255, 94, 142, 0.18), rgba(139, 92, 246, 0.12), transparent)",
        "card-glow": "radial-gradient(ellipse 60% 40% at 50% 0%, rgba(255, 94, 142, 0.08), transparent)",
      },
    },
  },
  plugins: [],
};
export default config;
