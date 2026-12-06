/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: { extend: { colors: { radar: { ink: '#08131d', panel: '#101f2b', teal: '#37d6bb', muted: '#92a4af' } } } },
  plugins: [],
};
