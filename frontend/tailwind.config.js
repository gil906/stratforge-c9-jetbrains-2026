/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        c9: {
          50: "#eef9ff",
          100: "#d8f2ff",
          400: "#38bdf8",
          500: "#00aeef",
          600: "#0284c7",
          700: "#0369a1",
        },
        jb: {
          500: "#6b57ff",
          600: "#5842eb",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
