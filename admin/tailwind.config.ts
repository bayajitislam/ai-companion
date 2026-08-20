import type { Config } from "tailwindcss";

export default {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Raw token refs (for body/bg CSS var)
        background:  "var(--background)",
        foreground:  "var(--foreground)",

        // Surface system
        surface: {
          DEFAULT:  "var(--surface)",
          elevated: "var(--surface-elevated)",
          input:    "var(--surface-input)",
        },

        // Border system
        border: {
          DEFAULT: "var(--border)",
          subtle:  "var(--border-subtle)",
          hover:   "var(--border-hover)",
        },

        // Text system
        muted: {
          DEFAULT: "var(--muted)",
          soft:    "var(--muted-soft)",
        },

        // Semantic action colors
        primary: {
          DEFAULT: "var(--primary)",
          hover:   "var(--primary-hover)",
        },

        // Brand palette (indigo scale)
        brand: {
          50:  "#EEF2FF",
          100: "#E0E7FF",
          400: "#818CF8",
          500: "#6366F1",
          600: "#4F46E5",
          700: "#4338CA",
          900: "#312E81",
        },
      },

      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Monaco", "Consolas", "monospace"],
      },

      borderRadius: {
        card:   "1rem",    // 16px — standard panel/card
        dialog: "1.25rem", // 20px — modals
      },

      boxShadow: {
        card:    "0 1px 3px rgba(0,0,0,0.4), 0 1px 2px rgba(0,0,0,0.3)",
        dialog:  "0 20px 60px rgba(0,0,0,0.6)",
        primary: "0 4px 14px rgba(99, 102, 241, 0.25)",
      },

      animation: {
        "spin-slow": "spin 2s linear infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
