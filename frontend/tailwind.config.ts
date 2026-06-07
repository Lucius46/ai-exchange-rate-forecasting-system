import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        night: "#050816",
        deep: "#0a1630",
        aqua: "#67e8f9",
        skyglass: "#8fdcff",
        mint: "#8ef3c8",
        coral: "#ffb38f",
        lavender: "#c2c9ff",
      },
      fontFamily: {
        display: ['"Space Grotesk"', "sans-serif"],
        body: ['"Manrope"', "sans-serif"],
      },
      boxShadow: {
        glass: "0 22px 70px rgba(2, 8, 23, 0.4)",
      },
      backgroundImage: {
        "hero-gradient":
          "radial-gradient(circle at top left, rgba(103, 232, 249, 0.22), transparent 34%), radial-gradient(circle at top right, rgba(96, 165, 250, 0.18), transparent 26%), linear-gradient(145deg, #040814 0%, #081a31 46%, #070b16 100%)",
      },
    },
  },
  plugins: [],
};

export default config;
