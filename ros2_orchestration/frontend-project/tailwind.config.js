/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/**/*.{js,jsx,ts,tsx}',
    '!**/node_modules/**',
  ],
  theme: {
    extend: {
      colors: {
        'lmu-green': '#009440',
      },
    },
  },
  plugins: [],
}
