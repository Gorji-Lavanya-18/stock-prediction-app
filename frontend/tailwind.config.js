/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        background: "#1A1A1A",
        card: "#222222",
        "muted-foreground": "#AAAAAA",
        primary: "#4F46E5",
        accent: "#F472B6",
        secondary: "#10B981",
      },
      backgroundImage: {
        "gradient-primary": "linear-gradient(to right, #4F46E5, #F472B6)",
      }
    },
  },
  plugins: [],
}
