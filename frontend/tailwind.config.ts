import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Athena's ink-and-parchment palette.
        ink: "#1a1a2e",
        parchment: "#faf9f6",
        athena: "#4c5fd5",
      },
    },
  },
  plugins: [],
};

export default config;
