/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        ink: {
          950: '#071f1c',
          900: '#0b2925',
          800: '#123c34',
        },
        mint: {
          100: '#eff8ef',
          200: '#d8efdc',
          300: '#b2cfb9',
          400: '#84b29b',
          500: '#5c9780',
        },
        coral: '#d58a70',
      },
      boxShadow: {
        panel: '0 18px 45px rgba(7, 31, 28, 0.12)',
      },
    },
  },
  plugins: [],
}
