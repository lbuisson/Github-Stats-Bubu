"""Lecture seule : contrôles des manifestes, écarts et signalement."""
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from stats import MODULES, REGISTRY, WEB, OWNER, require

IDS = {k: m["id_foundry"] for k, m in REGISTRY.items()}
HEALTH = Path("data/sante.json")
ANOMALIES = Path("data/anomalies.jsonl")
RETIREMENTS = Path("data/retraits.jsonl")


def read_jsonl(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def write_jsonl(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def fetch_manifest(url):
    # Seul le petit JSON est téléchargé, jamais le ZIP.
    with urlopen(Request(url, headers={"User-Agent": "Github-Stats-Bubu"}), timeout=30) as r:
        raw = r.read(65537)
        require(len(raw) <= 65536, "Manifeste trop volumineux")
        return json.loads(raw)


def validate_manifest(key, snapshot, fetch=fetch_manifest):
    repo = MODULES[key][1]
    stable = WEB + repo + "/releases/latest/download/module.json"
    current = next(z for z in snapshot["live"] if z["tag"] == snapshot["latest"])
    expected = WEB + repo + "/releases/download/" + current["tag"] + "/" + current["zip"]
    m = fetch(stable)
    require(m["id"] == IDS[key], f"{key}: identifiant du module modifié")
    # Certains modules distribuent aussi leur manifeste depuis la branche principale.
    if m["manifest"] != stable:
        main = f"https://raw.githubusercontent.com/{OWNER}/{repo}/main/module.json"
        require(REGISTRY[key].get("manifeste_main") is True and m["manifest"] == main,
                f"{key}: adresse de manifeste imprévue")
        require(fetch(main) == m, f"{key}: manifestes de main et de la publication différents")
    require(m["download"] == expected
            and m["version"] == current["tag"].lstrip("v"), f"{key}: manifeste incohérent")
    require(isinstance(m.get("compatibility"), dict) and m["compatibility"].get("minimum"),
            f"{key}: compatibilité manquante")
    return {"etat": "OK", "version": current["tag"], "asset": current["asset"],
            "manifest": m["manifest"], "download": expected, "compatibility": m["compatibility"]}


def fingerprint(modules):
    return {k: (m["latest"], sorted((z["tag"], z["release"], z["asset"], z["zip"])
                                  for z in m["live"])) for k, m in modules.items()}


def disappearances(previous, current, authorized=()):
    allowed = {(r["module"], r["asset"], r["release"]) for r in authorized}
    result = []
    for k in MODULES:
        live = {z["asset"] for z in current[k]["live"]}
        for z in previous.get(k, {}).get("live", []):
            if z["asset"] not in live and (k, z["asset"], z["release"]) not in allowed:
                result.append({"module": k, "tag": z["tag"], "release": z["release"],
                               "asset": z["asset"], "last_count": z["count"]})
    return result


def check(modules, previous, at, fetch=fetch_manifest):
    health = {k: validate_manifest(k, m, fetch) for k, m in modules.items()}
    missing = disappearances(previous, modules, read_jsonl(RETIREMENTS))
    return {"at": at, "modules": health, "anomalies": missing}


def persist(report):
    HEALTH.parent.mkdir(parents=True, exist_ok=True)
    HEALTH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for item in report["anomalies"]:
        write_jsonl(ANOMALIES, dict(at=report["at"], **item))
    return bool(report["anomalies"])


def load_health():
    return json.loads(HEALTH.read_text(encoding="utf-8")) if HEALTH.exists() else None
