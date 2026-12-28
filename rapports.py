"""Rapports mensuels, sur la base des écarts observés en heure de Paris."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from stats import REGISTRY, PARIS, day


def monthly_reports(rows, daily, monthly):
    last = {}
    for row in rows:
        last[day(row).strftime("%Y-%m")] = row
    for month, row in last.items():
        end = day(row)
        totals = daily[end]
        games = defaultdict(lambda: [0, 0, 0])
        stamp = datetime.fromisoformat(row["at"]).astimezone(PARIS).strftime("%d/%m/%Y à %H h %M")
        lines = [f"# Téléchargements de {month}", "", f"Dernier relevé du mois le {stamp} (Paris).",
                 "", "Les nouveaux téléchargements sont les hausses observées pendant le mois. "
                 "Le premier relevé de chaque module fixe son cumul initial. Les jours sans relevé ne sont pas estimés.",
                 "", "## Par module", "", "| Jeu | Module | Version | Nouveaux ZIP | Cumul | Étoiles |",
                 "|---|---|---|---:|---:|---:|"]
        for key in sorted(row["modules"]):
            snap, entry = row["modules"][key], REGISTRY[key]
            game = entry["jeu"]
            values = [monthly[month][key], totals[key], snap["stars"]]
            for i, value in enumerate(values):
                games[game][i] += value
            lines.append(f"| {game} | {entry['nom']} | {snap['latest']} | " +
                         " | ".join(map(str, values)) + " |")
        lines.extend(["", "## Par jeu", "", "| Jeu | Nouveaux ZIP | Cumul | Étoiles |", "|---|---:|---:|---:|"])
        for game, values in sorted(games.items()):
            lines.append(f"| {game} | " + " | ".join(map(str, values)) + " |")
        lines.append("| **Total** | " + " | ".join(str(sum(col)) for col in zip(*games.values())) + " |")
        yield f"rapports/{month}.md", "\n".join(lines)
