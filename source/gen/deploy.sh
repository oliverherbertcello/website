#!/bin/bash
# Build public/ from source/ (the page and the Biography PDF), then commit and push (Netlify publishes public/).
# Usage: source/gen/deploy.sh "commit message"     NOPUSH=1 source/gen/deploy.sh x   builds only.
# Languages: build.py builds those in LANGS (default "en de es"); it stops if a published language has untranslated text.
cd "$(dirname "$0")/../.." || exit 1
python3 source/gen/build.py || exit 1
[ -n "$NOPUSH" ] && exit 0; git add -A && git commit -qm "$1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git push -q origin main && git log --oneline -1
