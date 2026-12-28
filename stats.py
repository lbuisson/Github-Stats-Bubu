"""Relevés GitHub des modules publics. Python 3.11+, bibliothèque standard."""
import json
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
HISTORY = Path("data/releves.jsonl")
OWNER = "lbuisson"
VERSION = re.compile(r"v?(\d+\.\d+\.\d+)")
WEB = "https://github.com/" + OWNER + "/"
CENTRES = (OWNER + "/Github-Stats-Bubu",)
CENTRE = os.getenv("GITHUB_REPOSITORY", CENTRES[0])
if CENTRE not in CENTRES:
    raise ValueError("Dépôt central inattendu")
STATS = "https://github.com/" + CENTRE


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load_registry():
    registry = json.loads(Path(__file__).with_name("modules.json").read_text(encoding="utf-8"))
    if not isinstance(registry, dict) or not registry:
        raise ValueError("Registre vide")
    for key, m in registry.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key) or any(
            not re.fullmatch(r"[A-Za-z0-9._-]+", m[x]) for x in ("depot", "prefixe_zip", "id_foundry")
        ) or not re.fullmatch(r"#[a-fA-F0-9]{6}", m["couleur"]) or any(
            not m[x] or any(c in m[x] for c in "|<>\r\n") for x in ("nom", "jeu")
        ):
            raise ValueError("Registre invalide")
    if len({m["depot"].lower() for m in registry.values()}) != len(registry):
        raise ValueError("Dépôt en double")
    require(len({m["id_foundry"] for m in registry.values()}) == len(registry),
            "Identifiant Foundry en double")
    return registry


REGISTRY = load_registry()
MODULES = {k: (m["nom"], m["depot"], m["prefixe_zip"], m["couleur"]) for k, m in REGISTRY.items()}


def api(path):
    return github("repos/lbuisson/" + path)


def github(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Github-Stats-Bubu"}
    if token := os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + token
    req = Request("https://api.github.com/" + path, headers=headers)
    for delay in [1, 4, None]:
        try:
            with urlopen(req, timeout=25) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code < 500 or delay is None:
                raise
            time.sleep(delay)
        except (URLError, TimeoutError):
            if delay is None:
                raise
            time.sleep(delay)


def collect(key, get=api):
    label, repo, prefix, _ = MODULES[key]
    return collect_repo(label, repo, prefix, get)


def collect_repo(label, repo, prefix, get):
    meta = get(repo)
    require(meta["full_name"] == OWNER + "/" + repo and not meta["private"], "Dépôt inattendu")
    current = get(repo + "/releases/latest")
    seen, live = set(), []
    page = 1
    while True:
        batch = get(f"{repo}/releases?per_page=100&page={page}")
        require(isinstance(batch, list), "Liste GitHub invalide")
        for release in batch:
            if release["draft"] or release["prerelease"]:
                continue
            tag = release["tag_name"]
            match = VERSION.fullmatch(tag)
            require(match and tag not in seen, f"{label} · version inconnue ou en double")
            seen.add(tag)
            name = prefix + "-" + match[1] + ".zip"
            assets = {a["name"]: a for a in release["assets"] if a["state"] == "uploaded"}
            require(name in assets and "module.json" in assets, f"{label} {tag} · fichiers incomplets")
            z = assets[name]
            expected = WEB + repo + "/releases/download/" + tag + "/" + name
            require(z["browser_download_url"] == expected, "URL ZIP imprévue")
            require(type(z["download_count"]) is int and z["download_count"] >= 0, "Compteur invalide")
            live.append(dict(tag=tag, release=release["id"], asset=z["id"], zip=name,
                             count=z["download_count"]))
        if len(batch) < 100:
            break
        page += 1
    require(any(a["release"] == current["id"] and a["tag"] == current["tag_name"] for a in live),
            f"{label} · dernière version absente")
    require(len({a["asset"] for a in live}) == len(live), "ZIP en double")
    return dict(latest=current["tag_name"], stars=meta["stargazers_count"], live=live)


def day(row):
    return datetime.fromisoformat(row["at"]).astimezone(PARIS).date()


def analyse(rows):
    # Le dernier compteur de chaque ZIP reste acquis, même après retrait.
    # Un module ajouté ultérieurement a son propre relevé de départ (sans antidatage).
    ledger = {k: {} for k in MODULES}
    daily, changes, monthly = {}, {}, {}
    previous = ""
    seen = set()
    for row in rows:
        require(row["at"] > previous, "Horodatage hors séquence")
        previous = row["at"]
        require(set(row["modules"]) <= set(MODULES) and seen <= set(row["modules"]),
                "Module historique retiré du registre ou du relevé")
        before = {k: sum(z["count"] for z in ledger[k].values()) for k in MODULES}
        date = day(row)
        delta = changes.setdefault(date, {k: 0 for k in MODULES})
        for k, data in row["modules"].items():
            require(any(a["tag"] == data["latest"] for a in data["live"]), "Relevé incomplet")
            for z in data["live"]:
                old = ledger[k].get(z["asset"])
                if old:
                    require(old["count"] <= z["count"] and old["tag"] == z["tag"],
                            f"{k} · baisse du compteur ou réaffectation du ZIP")
                ledger[k][z["asset"]] = z
            total = sum(z["count"] for z in ledger[k].values())
            if k in seen:
                delta[k] += total - before[k]
            seen.add(k)
        daily[date] = {k: sum(z["count"] for z in ledger[k].values()) for k in MODULES}
    require(daily, "Historique absent")
    for date, delta in changes.items():
        month = monthly.setdefault(date.strftime("%Y-%m"), defaultdict(int))
        for k in MODULES:
            month[k] += delta[k]
    cutoff = max(daily) - timedelta(days=29)
    rolling = {k: sum(v[k] for d, v in changes.items() if d >= cutoff) for k in MODULES}
    return ledger, daily, changes, monthly, rolling


def read_history():
    return [json.loads(s) for s in HISTORY.read_text(encoding="utf-8").splitlines()]


def append(modules, reason, run="", at=None):
    rows = read_history() if HISTORY.exists() else []
    require(rows or reason == "initial", "Ne pas recréer le compteur sans son historique")
    now = at or datetime.now(timezone.utc).isoformat(timespec="microseconds")
    row = dict(at=now, reason=reason, run=run, modules=modules)
    rows.append(row)
    analyse(rows)
    HISTORY.parent.mkdir(exist_ok=True)
    with HISTORY.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    require(read_history() == rows, "Échec de la relecture")
    return rows


def missed(last, now):
    deadline = now.astimezone(timezone.utc).replace(hour=21, minute=37, second=0, microsecond=0)
    if deadline > now:
        deadline -= timedelta(days=1)
    return datetime.fromisoformat(last) < deadline


def run(mode=None):
    from dashboard import render, badge_errors
    from supervision import check, persist, fingerprint
    reason = mode or os.getenv("MODE") or "quotidien"
    require(reason in ("quotidien", "manuel", "avant-nettoyage", "apres-nettoyage", "publication", "poll"), "Mode invalide")
    history = read_history()
    previous = history[-1]["modules"]
    modules = {k: collect(k) for k in MODULES}
    instant = datetime.now(timezone.utc)
    now = instant.isoformat(timespec="microseconds")
    errors = badge_errors(history)
    if errors:
        warning = "Badges à régénérer – " + ", ".join(errors)
        print("::warning::" + warning)
        if summary := os.getenv("GITHUB_STEP_SUMMARY"):
            with open(summary, "a") as out:
                print(warning, file=out)
    if reason == "poll":
        if missed(history[-1]["at"], instant):
            reason = "rattrapage"
        elif fingerprint(modules) != fingerprint(previous):
            reason = "publication"
        elif errors or os.getenv("RECOVERY") == "true":
            reason = "controle"
        else:
            print("Aucun changement de publication (aucun nouveau relevé).")
            return False
    report = check(modules, previous, now)
    rows = append(modules, reason, os.getenv("GITHUB_RUN_ID", ""), at=now)
    warning = persist(report)
    render(rows)
    require(not badge_errors(rows), "Badges incohérents après génération")
    if warning:
        print("::warning::Disparition non confirmée d’un ZIP ; historique préservé.")
    if reason == "avant-nettoyage":
        record = Path("sauvegardes") / (rows[-1]["at"].replace(":", "-") + ".json")
        record.parent.mkdir(exist_ok=True)
        with record.open("x", encoding="utf-8") as f:
            json.dump(rows[-1], f, ensure_ascii=False, indent=2)
            f.write("\n")
        require(json.loads(record.read_text()) == read_history()[-1], "Sauvegarde incohérente")
        print("Sauvegarde contrôlée", record)
        if summary := os.getenv("GITHUB_STEP_SUMMARY"):
            with open(summary, "a") as f:
                print(f"[Relevé avant nettoyage]({STATS}/blob/main/{record})", file=f)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as f:
            print("### Santé des manifestes\n" + "\n".join(f"- {k}: {v['etat']} ({v['version']})" for k,v in report["modules"].items()), file=f)
            if warning:
                print("⚠️ Disparition non confirmée : consulter data/anomalies.jsonl.", file=f)
    return True


if __name__ == "__main__":
    run()
