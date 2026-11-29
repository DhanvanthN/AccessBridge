/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#070b10",
          900: "#0c1118",
          800: "#131b25",
          700: "#1c2735",
          600: "#2a394c",
        },
        mist: {
          100: "#eef3f8",
          300: "#b7c4d4",
          400: "#8a9bb0",
          500: "#6b7c93",
        },
        copper: {
          400: "#e0a45a",
          500: "#c8893a",
        },
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"IBM Plex Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
        display: ['"IBM Plex Sans"', "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};