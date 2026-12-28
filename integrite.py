"""Contrôle du journal, des retraits et des sauvegardes. Aucun accès réseau."""
import argparse
import hashlib
import json
from contextlib import chdir
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from stats import HISTORY, MODULES, REGISTRY, VERSION, analyse, read_history, require
from supervision import RETIREMENTS, ANOMALIES, read_jsonl

SEAL = Path("data/integrite.json")
LOGS = (HISTORY, RETIREMENTS, ANOMALIES)
CHECKPOINTS = Path("sauvegardes")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checkpoint(row):
    return CHECKPOINTS / (row["at"].replace(":", "-") + ".json")


def inspect(rows):
    _, daily, *_ = analyse(rows)
    previous = None
    ids, backups = {}, {}
    for row in rows:
        at = datetime.fromisoformat(row["at"])
        require(at.utcoffset() is not None and (previous is None or at > previous),
                "Ordre des relevés invalide")
        previous = at
        if row["reason"] == "avant-nettoyage":
            require(json.loads(checkpoint(row).read_bytes()) == row, "Checkpoint divergent")
            backups[(row["run"], row["at"])] = row
        for key, module in row["modules"].items():
            require(type(module["stars"]) is int and module["stars"] >= 0, "Étoiles invalides")
            for field in ("asset", "release", "tag"):
                require(len({z[field] for z in module["live"]}) == len(module["live"]),
                        f"{key} · doublon {field}")
            for z in module["live"]:
                require(all(type(z[k]) is int and z[k] > 0 for k in ("release", "asset"))
                        and type(z["count"]) is int and z["count"] >= 0, "Compteur ou identifiant invalide")
                match = VERSION.fullmatch(z["tag"])
                require(match and z["zip"] == f"{MODULES[key][2]}-{match[1]}.zip", "ZIP incohérent")
                identity = key, z["release"], z["tag"], z["zip"]
                require(ids.setdefault(z["asset"], identity) == identity, "ZIP réaffecté")
    require(set(CHECKPOINTS.glob("*.json")) == {checkpoint(r) for r in backups.values()},
            "Checkpoint orphelin")
    retired = set()
    for r in read_jsonl(RETIREMENTS):
        module = r["module"]
        matches = [row for (run, stamp), row in backups.items()
                   if run == r["run"] and stamp <= r["at"] and module in row["modules"]]
        require(len(matches) == 1, "Retrait sans checkpoint unique")
        snap = matches[0]["modules"][module]
        require(r["asset"] not in retired and r["tag"] != snap["latest"] and
                any(all(z[k] == r[k] for k in ("asset", "release", "tag", "count"))
                    for z in snap["live"]), "Retrait incohérent")
        retired.add(r["asset"])
    for item in read_jsonl(ANOMALIES):
        require(ids.get(item["asset"], ())[:3] == (item["module"], item["release"], item["tag"]),
                "Anomalie sans référence")
    return {k: daily[max(daily)][k] for k in rows[-1]["modules"]}


def inventory():
    rows = read_history()
    totals = inspect(rows)
    files = {}
    for path in (*LOGS, *sorted(CHECKPOINTS.glob("*.json")), *sorted(Path("plans").glob("*.json"))):
        raw = path.read_bytes()
        require(not raw or raw.endswith(b"\n"), f"Ligne incomplète dans {path}")
        files[str(path)] = [len(raw), digest(raw)]
    return dict(files=files, rows=len(rows), at=rows[-1]["at"], totals=totals,
                modules={k: [m["depot"], m["prefixe_zip"], m["id_foundry"]] for k, m in REGISTRY.items()
                         if k in rows[-1]["modules"]})


def verify(extend=False):
    old = json.loads(SEAL.read_bytes())
    current = inventory()
    if not extend:
        require(current == old, "Empreinte ou cumul divergent")
        return current
    for name, (size, sha) in old["files"].items():
        raw = Path(name).read_bytes()
        require((Path(name) in LOGS or size == len(raw)) and digest(raw[:size]) == sha,
                f"Historique modifié dans {name}")
    require(all(current["modules"].get(k) == v for k, v in old["modules"].items()),
            "Identité historique modifiée")
    SEAL.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
    return verify()


def archive(path):
    expected = verify()
    files = [Path(p) for p in expected["files"]] + [SEAL, Path("modules.json"), Path("data/sante.json"),
             Path("README.md"), Path("SUPERVISION.md"), *Path("data").glob("*.csv"),
             *Path("badges").glob("*.svg"), *Path("visuels").glob("*.svg"),
             *Path("rapports").glob("*.md")]
    with ZipFile(path, "x", ZIP_DEFLATED) as out:
        for f in files:
            out.write(f)
    restore_test(path)


def restore_test(path):
    from dashboard import render
    expected = verify()
    registry = json.loads(Path("modules.json").read_bytes())
    with ZipFile(path) as source, TemporaryDirectory() as tmp:
        names = source.namelist()
        require(len(names) == len(set(names)) and all(
            not Path(n).is_absolute() and ".." not in Path(n).parts and "\\" not in n
            for n in names), "Archive ambiguë")
        source.extractall(tmp)
        with chdir(tmp):
            require(json.loads(Path("modules.json").read_bytes()) == registry and verify() == expected,
                    "Copie restaurée différente de la référence")
            rows = read_history()
            require(json.loads(Path("data/sante.json").read_bytes())["at"] == rows[-1]["at"],
                    "Rapport de santé périmé")
            render(rows)
            require(verify() == expected, "La reconstruction a altéré les données")
    print("Restauration isolée validée", expected["rows"], expected["at"], expected["totals"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["verifier", "sceller", "sauvegarder", "tester"])
    parser.add_argument("archive", nargs="?", default="statistiques.zip")
    args = parser.parse_args()
    if args.action == "sauvegarder":
        archive(args.archive)
    elif args.action == "tester":
        restore_test(args.archive)
    else:
        print(verify(args.action == "sceller")["at"])
