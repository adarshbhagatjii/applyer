/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        ink: {
          950: '#081320',
          900: '#0d1d2e',
          800: '#153149',
        },
        mint: {
          300: '#77d5bc',
          400: '#56c8ab',
          500: '#43ad96',
        },
        coral: '#e88978',
      },
      boxShadow: {
        panel: '0 18px 45px rgba(5, 18, 31, 0.14)',
      },
    },
  },
  plugins: [],
}
