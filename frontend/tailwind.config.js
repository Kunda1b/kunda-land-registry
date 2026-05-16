/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,tsx,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        kunda: {
          sidebar: "#001a14",
          surface: "#0d2818",
          primary: "#004d33",
          "primary-hover": "#003d29",
          accent: "#0a7a52",
        }
      },
      boxShadow: {
        card: "0 1px 3px rgba(0, 0, 0, 0.06), 0 4px 12px rgba(0, 77, 51, 0.06)",
      },
    },
  },
  plugins: [],
}
