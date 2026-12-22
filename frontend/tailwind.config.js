/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: '#142638',
          light: '#1E3750',
          dark: '#0D1926',
        },
        terracotta: {
          DEFAULT: '#CC5933',
          hover: '#B54A27',
          soft: '#F9ECE7',
        },
        offwhite: '#FAFAF8',
        cream: '#F5F1E8',
        lightgray: '#E8EAED',
        charcoal: '#17191C',
      },
      fontFamily: {
        serif: ['"Playfair Display"', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
