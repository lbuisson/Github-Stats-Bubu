#!/usr/bin/env bash
set -euo pipefail
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
python3 -B integrite.py sceller
if [[ -d plans ]]; then git add -- plans; fi
if [[ -d rapports ]]; then git add -- rapports; fi
git add -- README.md SUPERVISION.md data badges visuels sauvegardes
if git diff --cached --quiet; then
  echo "Aucune donnée nouvelle."
  exit 0
fi
git commit -m "$1 · $(date -u +%FT%TZ)"
git push origin HEAD:main
git fetch origin main
test "$(git rev-parse HEAD)" = "$(git rev-parse FETCH_HEAD)"
git diff --exit-code HEAD FETCH_HEAD -- data sauvegardes badges README.md SUPERVISION.md visuels
echo "[Commit vérifié](https://github.com/$GITHUB_REPOSITORY/commit/$(git rev-parse HEAD))" >> "$GITHUB_STEP_SUMMARY"
