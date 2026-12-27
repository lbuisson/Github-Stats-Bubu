"""Production statique du tableau de bord et des compteurs intégrables."""
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from html import escape
from stats import analyse, MODULES, WEB, STATS, PARIS


def save(name, value):
    path = Path(name)
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(value.strip() + "\n", encoding="utf-8")


def label(x, y, value, size=16, color="#eaf7ff", weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="DejaVu Sans,Arial,sans-serif" '
            f'font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>')


def svg(w, h, alt, content, radius=12):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(alt)}"><title>{escape(alt)}</title>'
            f'<rect width="{w}" height="{h}" rx="{radius}" fill="#0b2035"/>{content}</svg>')


def badge(title, value, color):
    x = 20 + len(title)*7
    width = x + max(40, 20 + len(str(value))*9)
    body = label(x/2, 17, title, 12, "#eff8ff", 500, "middle")
    body += f'<rect x="{x}" y="2" width="{width-x-2}" height="22" rx="4" fill="{color}"/>'
    body += label((x+width-2)/2, 17, value, 12, "#082038", 700, "middle")
    return svg(width, 26, f"{title} · {value}", body, 6)


def chart(order, totals, daily):
    body = label(30, 38, "POLARIS    /    FOUNDRY VTT", 14, "#81d8f6", 700)
    body += label(914, 38, "ZIP  •  CUMUL", 14, "#a9c5df", 600, "end")
    body += label(30, 91, f"{sum(totals.values()):,}".replace(",", " "), 42, "#ffffff", 700)
    body += label(30, 119, "téléchargements", 16, "#abc8de")
    for i, key in enumerate(order):
        name, _, _, color = MODULES[key]
        y = 73 + 42*i
        body += label(246, y+5, name, 16, "#edf8ff", 600)
        body += f'<rect x="419" y="{y-7}" width="424" height="14" rx="7" fill="#213e57"/>'
        w = round(424*totals[key]/max(1, max(totals.values())), 1)
        body += f'<rect x="419" y="{y-7}" width="{w}" height="14" rx="7" fill="{color}"/>'
        body += label(915, y+6, totals[key], 17, color, 700, "end")
    dates = list(daily)[-30:]
    body += label(30, 211, "ÉVOLUTION DU CUMUL", 13, "#a9c5df", 700)
    if len(dates) < 2:
        body += label(30, 247, "Premier jour de suivi  ·  La courbe apparaîtra au prochain relevé journalier.", 16)
        height = 277
    else:
        vals = [sum(daily[d].values()) for d in dates]
        span = max(1, max(vals)-min(vals))
        pts = [(47 + round(839*(d-dates[0]).days/(dates[-1]-dates[0]).days),
                324 - round(78*(v-min(vals))/span)) for d, v in zip(dates, vals)]
        path = " ".join(f"{x},{y}" for x, y in pts)
        body += f'<polyline points="{path}" fill="none" stroke="#50decd" stroke-width="3"/>'
        for i, (x, y) in enumerate(pts):
            body += f'<circle cx="{x}" cy="{y}" r="4" fill="#50decd"/>'
            if i in (0, len(pts)-1):
                body += label(x, y-12, vals[i], 15, "#ffffff", 600, "middle")
                body += label(x, 355, dates[i].strftime("%d/%m"), 14, "#abc8de", 500, "middle")
        height = 375
    return svg(944, height, "Téléchargements cumulés des modules Polaris", body)


def table(periods, limit):
    fields = "| Période | Calendaria | Dices | Station | Total |\n|---|---:|---:|---:|---:|\n"
    return fields + "\n".join(f"| {d} | " + " | ".join(str(values[k]) for k in MODULES)
                              + f" | **{sum(values.values())}** |"
                              for d, values in list(periods.items())[::-1][:limit])


def render(rows):
    ledger, daily, changes, monthly, rolling = analyse(rows)
    latest = rows[-1]
    end = max(daily)
    totals = daily[end]
    order = sorted(MODULES, key=lambda k: -totals[k])
    stamp = datetime.fromisoformat(latest["at"]).astimezone(PARIS).strftime("%d/%m/%Y à %H h %M")
    save("visuels/classement.svg", chart(order, totals, daily))
    entries, versions = [], []
    for k in order:
        title, repo, _, color = MODULES[k]
        current = latest["modules"][k]
        tag = current["latest"]
        by_tag = defaultdict(int)
        for z in ledger[k].values():
            by_tag[z["tag"]] += z["count"]
        for code, name, count in [("total", "ZIP cumulés", totals[k]), ("version", tag, by_tag[tag]),
                                  ("30j", "30 jours", rolling[k])]:
            save(f"badges/{k}-{code}.svg", badge(name, count, color))
        url = WEB + repo
        entries.append(f"| [{title}]({url}) | [{tag}]({url}/releases/latest) | **{totals[k]}** | "
                       f"{by_tag[tag]} | {rolling[k]} | {current['stars']} | "
                       f"[ZIP]({url}/releases/download/{tag}/{MODULES[k][2]}-{tag.lstrip('v')}.zip) · "
                       f"[Manifeste]({url}/releases/latest/download/module.json) |")
        for t, count in reversed(by_tag.items()):
            status = "Actuelle" if t == tag else ("Disponible" if any(z["tag"] == t for z in current["live"]) else "Archivée")
            versions.append(f"| {title} | {t} | {count} | {status} |")
    for name, mapping in [("jours", changes), ("mois", monthly), ("cumuls", daily)]:
        lines = ["periode," + ",".join(MODULES) + ",total"]
        for d, v in mapping.items():
            lines.append(",".join([str(d), *(str(v[k]) for k in MODULES), str(sum(v.values()))]))
        save("data/" + name + ".csv", "\n".join(lines))
    save("README.md", f"""# Polaris-Stats-Bubu

**Modules Polaris pour Foundry VTT** · Relevé du {stamp} (Paris) · [État des relevés]({STATS}/actions/workflows/stats.yml)

![Classement des téléchargements par module et évolution du total](visuels/classement.svg)

## Classement des modules

| Module | Version | ZIP cumulés | ZIP de cette version | 30 jours | Étoiles | Installation |
|---|---|---:|---:|---:|---:|---|
{chr(10).join(entries)}

Les compteurs mesurent les téléchargements des ZIP officiels, y compris les mises à jour et les essais. Une même personne peut télécharger plusieurs fois. Aucun suivi des joueurs dans Foundry.

**Début du suivi le {min(daily).strftime('%d/%m/%Y')}.** Le cumul comprend les {sum(a['count'] for m in rows[0]['modules'].values() for a in m['live'])} téléchargements déjà observés au départ. Les indicateurs de période comptent les nouveaux téléchargements constatés après ce relevé initial. Les anciennes publications supprimées avant cette date sont exclues.

## Nouveaux téléchargements

### Par jour

{table(changes, 7)}

### Par mois

{table(monthly, 12)}

Les écarts sont rattachés au jour du relevé en heure de Paris. Les 30 jours comprennent la journée en cours et les 29 précédentes, dans la limite de l’historique disponible.

[Export journalier](data/jours.csv) · [Export mensuel](data/mois.csv) · [Cumuls](data/cumuls.csv) · [Relevés GitHub](data/releves.jsonl)

## Historique par version

| Module | Version | ZIP cumulés | Publication |
|---|---|---:|---|
{chr(10).join(versions)}

## Avant un nettoyage

[Créer une sauvegarde dans GitHub Actions]({STATS}/actions/workflows/stats.yml) · [Procédure et contrôles](MAINTENANCE.md) · [Sauvegardes](sauvegardes)

Choisir **Run workflow → main → avant-nettoyage**. Attendre la réussite et vérifier le relevé avant de retirer une ancienne publication. Le relevé quotidien et cette sauvegarde ne suppriment aucun fichier des modules.

---

Laurent BUISSON « bubu » · [💗 Soutenir mon travail sur GitHub Sponsors](https://github.com/sponsors/lbuisson)
""")
