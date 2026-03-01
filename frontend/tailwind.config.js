import forms from "@tailwindcss/forms";

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef9ff",
          100: "#d8f1ff",
          200: "#b9e7ff",
          300: "#89daff",
          400: "#52c3ff",
          500: "#2aa3ff",
          600: "#1484f5",
          700: "#0d6ce1",
          800: "#1157b6",
          900: "#144b8f",
        },
        surface: {
          0: "#0a0a0f",
          1: "#12121a",
          2: "#1a1a25",
          3: "#222230",
        },
      },
    },
  },
  plugins: [forms],
};
