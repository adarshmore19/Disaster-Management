import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ["var(--font-geist-sans)", "Inter", "system-ui", "sans-serif"],
        sans: ["var(--font-geist-sans)", "Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["var(--font-geist-mono)", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      colors: {
        canvas: "var(--bg)",
        surface: {
          DEFAULT: "var(--surface)",
          raised: "var(--surface-raised)",
          muted: "var(--surface-muted)",
          hover: "var(--surface-hover)",
        },
        hero: {
          DEFAULT: "var(--hero-bg)",
          fg: "var(--hero-fg)",
          muted: "var(--hero-muted)",
          line: "var(--hero-border)",
        },
        ink: {
          DEFAULT: "var(--fg)",
          muted: "var(--fg-muted)",
        },
        line: {
          DEFAULT: "var(--border)",
          strong: "var(--border-strong)",
        },
        accent: {
          DEFAULT: "var(--accent)",
          strong: "var(--accent-strong)",
          fg: "var(--accent-fg)",
        },
        focus: "var(--focus)",
        ok: {
          bg: "var(--ok-bg)",
          border: "var(--ok-border)",
          fg: "var(--ok-fg)",
        },
        warn: {
          bg: "var(--warn-bg)",
          border: "var(--warn-border)",
          fg: "var(--warn-fg)",
        },
        danger: {
          bg: "var(--danger-bg)",
          border: "var(--danger-border)",
          fg: "var(--danger-fg)",
        },
        info: {
          bg: "var(--info-bg)",
          border: "var(--info-border)",
          fg: "var(--info-fg)",
        },
        model: {
          bg: "var(--model-bg)",
          border: "var(--model-border)",
          fg: "var(--model-fg)",
        },
        neutral: {
          bg: "var(--neutral-bg)",
          border: "var(--neutral-border)",
          fg: "var(--neutral-fg)",
        },
      },
    },
  },
  plugins: [],
};

export default config;
