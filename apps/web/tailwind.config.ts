import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class", '[data-theme="dark"]'],
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "Roboto", "Arial", "sans-serif"],
      },
      colors: {
        primary: {
          light: "#E0F2FE",
          DEFAULT: "#0EA5E9",
          dark: "#0369A1",
        },
        secondary: {
          light: "#FEF9C3",
          DEFAULT: "#EAB308",
          dark: "#A16207",
        },
        accent: {
          light: "#F0FDF4",
          DEFAULT: "#22C55E",
          dark: "#15803D",
        },
        brand: {
          pink: "#F472B6",
          purple: "#A78BFA",
          orange: "#FB923C",
          blue: "#60A5FA",
        }
      },
      // Text only: the usual shades are fine as fills, but as letters on white
      // or on a pastel card they stay under the 4.5:1 that small text needs.
      textColor: {
        primary: { DEFAULT: "#0369A1" },
        slate: { 400: "#56657A", 500: "#4F5D72" },
        sky: { 500: "#0369A1", 600: "#0369A1" },
        amber: { 500: "#A14A06", 600: "#A14A06" },
        emerald: { 500: "#047857", 600: "#047857" },
        violet: { 400: "#7C3AED", 500: "#6D28D9" },
        indigo: { 500: "#4F46E5" },
        rose: { 400: "#BE123C", 500: "#BE123C" },
      },
      borderRadius: {
        "card": "1.5rem",
      }
    },
  },
  plugins: [],
};
export default config;
