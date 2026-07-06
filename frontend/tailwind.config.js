/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#050816",
        card: "rgba(255, 255, 255, 0.05)",
        primary: "#4F8CFF",
        secondary: "#00E5FF",
        success: "#00FF9D",
        warning: "#FFB547",
        danger: "#FF5C7A",
        textMain: "#FFFFFF",
        textMuted: "#A6B0CF",
      },
      fontFamily: {
        sans: ['Space Grotesk', 'sans-serif'],
      },
      boxShadow: {
        'glow-primary': '0 0 20px rgba(79, 140, 255, 0.5)',
        'glow-secondary': '0 0 20px rgba(0, 229, 255, 0.5)',
        'glow-success': '0 0 20px rgba(0, 255, 157, 0.5)',
        'glow-warning': '0 0 20px rgba(255, 181, 71, 0.5)',
        'glow-danger': '0 0 20px rgba(255, 92, 122, 0.5)',
      },
      animation: {
        'scan': 'scan 3s linear infinite',
      },
      keyframes: {
        scan: {
          '0%': { transform: 'translateY(-100%)' },
          '100%': { transform: 'translateY(100%)' },
        }
      }
    },
  },
  plugins: [],
}
