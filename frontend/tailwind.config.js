/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        display: ['Manrope', 'Inter', 'ui-sans-serif', 'sans-serif'],
      },
      colors: {
        forest: { 50: '#f0f6ed', 100: '#e2eddb', 500: '#54834d', 600: '#426c3d', 700: '#345633', 900: '#1b3523' },
        canvas: '#f6f8f2',
      },
      boxShadow: {
        card: '0 18px 55px -32px rgba(31, 57, 35, 0.24)',
      },
    },
  },
  plugins: [],
}
