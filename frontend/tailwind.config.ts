import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef5f9",
          100: "#d7e8f0",
          200: "#b0d1e1",
          300: "#7fb3cc",
          400: "#4d8fb0",
          500: "#2f7195",
          600: "#245a78",
          700: "#1e485f",
          800: "#1a3a5c",
          900: "#0f2436",
        },
        accent: {
          500: "#0e7c86",
          600: "#0b636b",
        },
      },
    },
  },
  plugins: [],
};

export default config;
