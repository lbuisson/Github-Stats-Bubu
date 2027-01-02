"""Production statique du tableau de bord et des compteurs intégrables."""
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict
from html import escape
from stats import analyse, MODULES, REGISTRY, WEB, STATS, PARIS
from supervision import load_health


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
    body = label(30, 38, "BUBU  /  FOUNDRY VTT", 14, "#81d8f6", 700)
    body += label(914, 38, "ZIP • CUMUL", 14, "#a9c5df", 600, "end")
    body += label(30, 93, f"{sum(totals.values()):,}".replace(",", " "), 42, "#ffffff", 700)
    body += label(30, 120, "téléchargements", 16, "#abc8de")
    for i, key in enumerate(order):
        name, _, _, color = MODULES[key]
        y = 161 + 40*i
        display = name if len(name) <= 38 else name[:37] + "…"
        body += label(30, y+5, display, 16, "#edf8ff", 600)
        body += f'<rect x="390" y="{y-7}" width="450" height="14" rx="7" fill="#213e57"/>'
        w = round(450*totals[key]/max(1, max(totals.values())), 1)
        body += f'<rect x="390" y="{y-7}" width="{w}" height="14" rx="7" fill="{color}"/>'
        body += label(915, y+6, totals[key], 17, color, 700, "end")
    offset = 161 + 40*len(order)
    dates = list(daily)[-30:]
    body += label(30, offset+15, "ÉVOLUTION DU CUMUL", 13, "#a9c5df", 700)
    if len(dates) < 2:
        body += label(30, offset+48, "Premier jour de suivi · La courbe apparaîtra au prochain jour relevé.", 16)
        height = offset+75
    else:
        vals = [sum(daily[d].values()) for d in dates]
        span = max(1, max(vals)-min(vals))
        pts = [(47 + round(839*(d-dates[0]).days/(dates[-1]-dates[0]).days),
                offset+130 - round(78*(v-min(vals))/span)) for d, v in zip(dates, vals)]
        path = " ".join(f"{x},{y}" for x, y in pts)
        body += f'<polyline points="{path}" fill="none" stroke="#50decd" stroke-width="3"/>'
        for i, (x, y) in enumerate(pts):
            body += f'<circle cx="{x}" cy="{y}" r="4" fill="#50decd"/>'
            if i in (0, len(pts)-1):
                body += label(x, y-12, vals[i], 15, "#ffffff", 600, "middle")
                body += label(x, offset+159, dates[i].strftime("%d/%m"), 14, "#abc8de", 500, "middle")
        height = offset+183
    return svg(944, height, "Téléchargements cumulés des développements de Bubu", body)


def table(periods, limit):
    fields = "| Période | " + " | ".join(MODULES[k][0] for k in MODULES) + " | Total |\n"
    fields += "|---|" + "---:|" * (len(MODULES)+1) + "\n"
    return fields + "\n".join(f"| {d} | " + " | ".join(str(values[k]) for k in MODULES)
                              + f" | **{sum(values.values())}** |"
                              for d, values in list(periods.items())[::-1][:limit])


def badge_errors(rows):
    ledger, daily, _, _, rolling = analyse(rows)
    errors = []
    for k, module in rows[-1]["modules"].items():
        tag = module["latest"]
        count = sum(z["count"] for z in ledger[k].values() if z["tag"] == tag)
        for suffix, title, value in (("total", "ZIP cumulés", daily[max(daily)][k]),
                                     ("version", tag, count), ("30j", "30 jours", rolling[k])):
            path = Path(f"badges/{k}-{suffix}.svg")
            expected = (badge(title, value, MODULES[k][3]) + "\n").encode()
            if not path.is_file() or path.read_bytes() != expected:
                errors.append(path.name)
    return errors


def render(rows):
    from rapports import monthly_reports
    ledger, daily, changes, monthly, rolling = analyse(rows)
    for path, report in monthly_reports(rows, daily, monthly):
        save(path, report)
    latest = rows[-1]
    end = max(daily)
    totals = daily[end]
    order = sorted(latest["modules"], key=lambda k: -totals[k])
    stamp = datetime.fromisoformat(latest["at"]).astimezone(PARIS).strftime("%d/%m/%Y à %H h %M")
    save("visuels/classement.svg", chart(order, totals, daily))
    entries, versions = [], []
    windows = {n: {k: sum(v[k] for d, v in changes.items() if d >= end - timedelta(days=n-1))
                   for k in MODULES} for n in (7, 30, 90, 365)}
    health = load_health()
    health_rows = []
    for k in order:
        h = (health or {}).get("modules", {}).get(k, {})
        status = "OK" if h.get("version") == latest["modules"][k]["latest"] and h.get("etat") == "OK" and health.get("at") == latest["at"] else "Non vérifié"
        health_rows.append(f"| {MODULES[k][0]} | {status} | {h.get('version', '—')} |")
    from securite import unresolved
    warns = (health or {}).get("anomalies", []) or (unresolved(rows) if set(latest["modules"]) == set(MODULES) else [])
    alert = ("⚠️ Disparition non confirmée. Cumul conservé. Consulter [les anomalies](data/anomalies.jsonl)." if warns else
             "Aucune disparition non confirmée lors du dernier contrôle." if health and health.get("at") else "Contrôle des manifestes en attente d’un premier relevé.")
    star_days = {}
    for row in rows:
        day = datetime.fromisoformat(row["at"]).astimezone(PARIS).date()
        star_days[day] = {k: row["modules"].get(k, {}).get("stars", 0) for k in MODULES}
    window_rows = "\n".join(f"| {MODULES[k][0]} | " + " | ".join(str(windows[n][k]) for n in windows) + " |" for k in order)
    window_rows += "\n| **Total** | " + " | ".join(str(sum(windows[n].values())) for n in windows) + " |"
    star_rows = "\n".join(f"| {MODULES[k][0]} | {latest['modules'][k]['stars']} | {latest['modules'][k]['stars'] - next(r['modules'][k]['stars'] for r in rows if k in r['modules']):+d} |" for k in order)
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
        entries.append(f"| {REGISTRY[k]['jeu']} | [{title}]({url}) | {tag} | **{totals[k]}** | "
                       f"{by_tag[tag]} | {rolling[k]} | {current['stars']} |")
        for t, count in reversed(by_tag.items()):
            status = "Actuelle" if t == tag else ("Disponible" if any(z["tag"] == t for z in current["live"]) else "Archivée")
            versions.append(f"| {title} | {t} | {count} | {status} |")
    for name, mapping in [("jours", changes), ("mois", monthly), ("cumuls", daily), ("etoiles", star_days)]:
        lines = ["periode," + ",".join(MODULES) + ",total"]
        for d, v in mapping.items():
            lines.append(",".join([str(d), *(str(v[k]) for k in MODULES), str(sum(v.values()))]))
        save("data/" + name + ".csv", "\n".join(lines))
    games = sorted({REGISTRY[k]["jeu"] for k in order})
    game_rows = "\n".join(
        f"| {g} | {sum(REGISTRY[k]['jeu'] == g for k in order)} | "
        f"{sum(totals[k] for k in order if REGISTRY[k]['jeu'] == g)} | "
        f"{sum(rolling[k] for k in order if REGISTRY[k]['jeu'] == g)} | "
        f"{sum(latest['modules'][k]['stars'] for k in order if REGISTRY[k]['jeu'] == g)} |"
        for g in games)
    save("SUPERVISION.md", f"""# Supervision des développements de Bubu

Dernier relevé statistique : {stamp} (Paris).

| Module | Manifeste + ZIP (métadonnées) | Version vérifiée |
|---|---|---|
{chr(10).join(health_rows)}

{alert}

[Dernier audit et candidatures]({STATS}/actions/workflows/audit.yml) · [Contrôles GitHub Actions]({STATS}/actions) · [Rapport de santé](data/sante.json) · [Historique des anomalies](data/anomalies.jsonl) · [Maintenance](MAINTENANCE.md)
""")
    save("README.md", f"""# Github-Stats-Bubu

**Statistiques et suivi des développements de Laurent BUISSON « bubu » · v1.3.0** · Relevé du {stamp} (Paris) · [État des relevés]({STATS}/actions/workflows/stats.yml)

[Présentation](#présentation-rapide) · [Installation](#installation-et-mise-à-jour) · [Manuel](#manuel-utilisateur) · [Journal](#journal-des-modifications) · [Crédits](#crédits)

## Présentation rapide

Combien de ZIP ont été téléchargés depuis le début du suivi ? Le graphique donne le cumul par module et son évolution. Le [classement](#classement-des-modules) distingue la version actuelle des précédentes.

![Classement des téléchargements par module et évolution du total](visuels/classement.svg)

*Le graphique et les tableaux sont produits à partir du même relevé GitHub.*

## Installation et mise à jour

Consultez cette page sans installation. La date en tête indique le dernier relevé, en heure de Paris. Si un badge semble en retard, comparez le tableau à [l’historique des relevés](data/releves.jsonl) avant de signaler un écart.

## Manuel utilisateur

- **Comparer deux modules** — utilisez la même colonne. « ZIP cumulés » additionne les versions suivies. « ZIP de cette version » concerne la seule version affichée.
- **Mesurer une évolution** — consultez les [nouveaux téléchargements](#nouveaux-téléchargements). Les fenêtres se chevauchent. Ne les additionnez pas.
- **Retrouver une ancienne version** — cherchez son numéro dans [l’historique](#historique-par-version). Une ligne archivée reste dans le cumul.
- **Vérifier un écart** — comparez le [premier relevé](#début-du-suivi-par-module) aux exports. Par exemple, 10 ZIP au départ puis 13 au relevé suivant donnent 3 nouveaux téléchargements. Pour un relevé manquant, consultez la [supervision](SUPERVISION.md) et les [incidents](https://github.com/lbuisson/Github-Stats-Bubu/issues).

**Après une mise à jour**, la colonne « ZIP de cette version » peut afficher zéro alors que le cumul reste élevé. Retrouvez le numéro précédent dans [Historique par version](#historique-par-version). Pour connaître les téléchargements de toutes les versions sur une période, utilisez plutôt les [exports par jour](data/jours.csv) ou [par mois](data/mois.csv).

**Un projet manque au classement ?** Vérifiez d’abord la [liste des modules suivis](SUPERVISION.md). La publication d’un dépôt public ne suffit pas à faire apparaître un compteur.

### Classement des modules

| Jeu | Module | Version | ZIP cumulés | ZIP de cette version | 30 jours | Étoiles |
|---|---|---|---:|---:|---:|---:|
{chr(10).join(entries)}

Les compteurs mesurent les téléchargements des ZIP officiels, y compris les mises à jour et les essais. Une même personne peut télécharger plusieurs fois. Aucun suivi des joueurs dans Foundry.

**Début du suivi le {min(daily).strftime('%d/%m/%Y')}.** Les cumuls incluent les téléchargements déjà observés au premier relevé de chaque module ; les périodes ne comptent que les écarts constatés ensuite. Les publications supprimées avant le suivi sont exclues. Les modules couvrent plusieurs jeux au fur et à mesure des développements.

**Total des ZIP suivis : {sum(totals.values())}** · **{len(order)} modules** · **{len(games)} jeu{"" if len(games)==1 else "x"}**

### Statistiques par jeu

| Jeu | Modules | ZIP cumulés | 30 jours | Étoiles |
|---|---:|---:|---:|---:|
{game_rows}

### Nouveaux téléchargements

| Module | 7 jours | 30 jours | 90 jours | 365 jours |
|---|---:|---:|---:|---:|
{window_rows}

Les fenêtres se terminent au dernier relevé et couvrent seulement l’historique disponible.

#### Par jour

{table(changes, 7)}

#### Par mois

{table(monthly, 12)}

Les écarts sont rattachés au jour du relevé en heure de Paris. Les 30 jours comprennent la journée en cours et les 29 précédentes, dans la limite de l’historique disponible.

[Rapports mensuels par module et par jeu](rapports/) · [Export journalier](data/jours.csv) · [Export mensuel](data/mois.csv) · [Cumuls](data/cumuls.csv) · [Relevés GitHub](data/releves.jsonl)

### Étoiles GitHub

| Module | Étoiles | Variation depuis le début du suivi |
|---|---:|---:|
{star_rows}

[Historique journalier des étoiles](data/etoiles.csv)

### Début du suivi par module

| Module | Premier relevé | ZIP déjà observés au départ |
|---|---|---:|
{chr(10).join(f"| {MODULES[k][0]} | {next(r['at'] for r in rows if k in r['modules'])[:10]} | {sum(z['count'] for z in next(r['modules'][k] for r in rows if k in r['modules'])['live'])} |" for k in order)}

### Historique par version

| Module | Version | ZIP cumulés | Publication |
|---|---|---:|---|
{chr(10).join(versions)}

## Journal des modifications

La version 1.3.0 ajoute les rapports mensuels, le rattrapage des relevés manqués et le contrôle des badges. Retrouvez [l’historique du tableau de bord](CHANGELOG.md) et la [méthode de collecte](MAINTENANCE.md).

## Crédits

---
Laurent BUISSON « bubu » · Données GitHub, sans télémétrie Foundry VTT.
""")
