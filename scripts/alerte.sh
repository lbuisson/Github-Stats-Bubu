#!/usr/bin/env bash
set -euo pipefail
title="Alerte de supervision Github-Stats-Bubu"
body="Un contrôle nécessite une vérification : https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID. Consulter le résumé, le journal et data/anomalies.jsonl. Aucune suppression automatique depuis le collecteur."
number=$(gh issue list --repo "$GITHUB_REPOSITORY" --state open --limit 100 --json number,title --jq '.[] | select(.title == "Alerte de supervision Github-Stats-Bubu") | .number' | head -n 1)
if [[ -n "$number" ]]; then
  gh issue comment "$number" --repo "$GITHUB_REPOSITORY" --body "$body"
else
  gh issue create --repo "$GITHUB_REPOSITORY" --title "$title" --body "$body"
fi
