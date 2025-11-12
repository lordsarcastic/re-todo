import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,html}"],
  theme: {
    extend: {
      colors: {
        prioritized: "#F59E0B",
        sensitive: "#F97316"
      }
    }
  },
  plugins: []
} satisfies Config;
