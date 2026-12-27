"""Relevés GitHub des trois modules publics. Python 3.11+, bibliothèque standard."""
import json
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
HISTORY = Path("data/releves.jsonl")
OWNER = "lbuisson"
MODULES = {
    "calendaria": ("Calendaria", "Polaris-Calendaria-Bubu", "polaris-calendaria", "#50decd"),
    "dices": ("Dices", "Polaris-Dices-Bubu", "Polaris-Dices-Bubu", "#60b8ff"),
    "station": ("Station abyssale", "Polaris-Station-Bubu", "Polaris-Station-Abyssale-Bubu", "#ffc270"),
}
VERSION = re.compile(r"v?(\d+\.\d+\.\d+)")
WEB = "https://github.com/lbuisson/"
STATS = WEB + "Polaris-Stats-Bubu"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Polaris-Stats-Bubu"}
    if token := os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + token
    req = Request("https://api.github.com/repos/lbuisson/" + path, headers=headers)
    for delay in [1, 4, None]:
        try:
            with urlopen(req, timeout=25) as response:
                return json.load(response)
        except (URLError, TimeoutError):
            if delay is None:
                raise
            time.sleep(delay)


def collect(key, get=api):
    label, repo, prefix, _ = MODULES[key]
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
    # Le dernier compteur de chaque fichier reste acquis quand la publication disparaît.
    ledger = {k: {} for k in MODULES}
    daily = {}
    previous = ""
    for row in rows:
        require(row["at"] > previous, "Horodatage hors séquence")
        previous = row["at"]
        for k in MODULES:
            data = row["modules"][k]
            require(any(a["tag"] == data["latest"] for a in data["live"]), "Relevé incomplet")
            for z in data["live"]:
                old = ledger[k].get(z["asset"])
                if old:
                    require(old["count"] <= z["count"] and old["tag"] == z["tag"],
                            f"{k} · baisse du compteur ou réaffectation du ZIP")
                ledger[k][z["asset"]] = z
        totals = {k: sum(a["count"] for a in ledger[k].values()) for k in MODULES}
        if len(daily) == 0:
            baseline = totals.copy()
        daily[day(row)] = totals
    require(daily, "Historique absent")
    changes, monthly = {}, {}
    last = baseline
    for date, totals in daily.items():
        changes[date] = {k: totals[k] - last[k] for k in MODULES}
        month = monthly.setdefault(date.strftime("%Y-%m"), defaultdict(int))
        for k in MODULES:
            month[k] += changes[date][k]
        last = totals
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


if __name__ == "__main__":
    from dashboard import render
    reason = os.getenv("MODE") or "quotidien"
    require(reason in ("quotidien", "manuel", "avant-nettoyage"), "Mode invalide")
    rows = append({k: collect(k) for k in MODULES}, reason, os.getenv("GITHUB_RUN_ID", ""))
    render(rows)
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
