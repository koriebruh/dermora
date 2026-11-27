#!/usr/bin/env sh
# Build the Tailwind utilities used by the templates and JS into app/static/css/tw.css.
# Run after adding new Tailwind classes. Needs Node (npx downloads tailwindcss 3.4.17 once).
cd "$(dirname "$0")/.." && npx -y tailwindcss@3.4.17 -c tailwind.config.js -i app/static/css/src/tw.css -o app/static/css/tw.css --minify
