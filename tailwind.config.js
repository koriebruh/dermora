// Tailwind build config (was inline in base.html with the Play CDN). Rebuild: scripts/build_css.sh
module.exports = {
  content: ['app/templates/**/*.html', 'app/static/js/**/*.js', 'app/locales/**/*.json', 'app/**/*.py'],
  theme: { extend: {
    colors: {
      cream: '#fff8f1', ink: '#2d2a32', soft: '#625d68', line: 'rgb(45 42 50 / 0.12)',
      mint: { 50: '#f1fbf6', 100: '#e3f7ee', 300: '#a8e6cf', 500: '#3dbf95', 700: '#1c7d5e' },
      peach: { 100: '#ffeee6', 300: '#ffc4ad', 500: '#ff9a7a', 700: '#b4532f' },
      sky: { 100: '#e6f4ff', 300: '#a8d8ff', 500: '#5bb4f5', 700: '#1f6fa8' },
      butter: { 100: '#fff7d6', 300: '#ffe38a', 700: '#8a6a00' },
      bubble: { 100: '#ffe8f0', 300: '#ffb3cb', 700: '#a3264f' },
      lime: { 100: '#f1fbd9', 300: '#c9f27b', 700: '#4d6b0f' },
    },
    fontFamily: { display: ['Fredoka', 'system-ui', 'sans-serif'], sans: ['Nunito', 'system-ui', 'sans-serif'], hand: ['"Gochi Hand"', 'cursive'] },
  } },
};
