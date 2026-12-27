"""Sauvegarde obligatoire avant retrait d’une ancienne publication. Nécessite gh."""
import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from urllib.request import urlopen
from stats import MODULES, VERSION, STATS, WEB, collect, require

CENTRE = "lbuisson/Polaris-Stats-Bubu"


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def get(path):
    return json.loads(gh("api", "repos/lbuisson/" + path))


def remote(file, ref="main"):
    return gh("api", "-H", "Accept: application/vnd.github.raw+json",
              "repos/" + CENTRE + "/contents/" + file + "?ref=" + ref)


def checkpoint():
    start = datetime.now(timezone.utc)
    gh("workflow", "run", "stats.yml", "--repo", CENTRE, "--ref", "main", "-f", "mode=avant-nettoyage")
    print("Sauvegarde demandée. Contrôle du commit distant en cours…")
    for _ in range(60):
        time.sleep(8)
        head = get("Polaris-Stats-Bubu/branches/main")["commit"]["sha"]
        log = remote("data/releves.jsonl", head)
        row = json.loads(log.splitlines()[-1])
        if row["reason"] != "avant-nettoyage" or datetime.fromisoformat(row["at"]) < start:
            continue
        run = get("Polaris-Stats-Bubu/actions/runs/" + str(int(row["run"])))
        if run["status"] != "completed":
            continue
        require(run["conclusion"] == "success", "Exécution GitHub en échec")
        path = "sauvegardes/" + row["at"].replace(":", "-") + ".json"
        require(json.loads(remote(path, head)) == row, "Relevé et sauvegarde différents")
        print("Sauvegarde vérifiée", STATS + "/blob/" + head + "/" + path)
        return row
    raise TimeoutError("Sauvegarde non confirmée. Aucune suppression.")


def target(snapshot, now, tag):
    require(VERSION.fullmatch(tag), "Version invalide")
    version = lambda t: tuple(map(int, VERSION.fullmatch(t)[1].split(".")))
    require(version(tag) < version(now["latest"]), "Seule une ancienne version peut être retirée")
    require(snapshot["latest"] == now["latest"], "La version actuelle a changé")
    old = next((z for z in now["live"] if z["tag"] == tag), None)
    require(old and old in snapshot["live"], "ZIP absent ou compteur modifié depuis la sauvegarde")
    return old


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", choices=MODULES)
    parser.add_argument("tag", help="Version à examiner, par exemple v1.0.0")
    parser.add_argument("--supprimer", action="store_true", help="Retirer la publication après confirmation")
    args = parser.parse_args()
    key, tag = args.module, args.tag
    repo = MODULES[key][1]
    row = checkpoint()
    saved = row["modules"][key]
    old = target(saved, collect(key, get), tag)
    print(repo, old["zip"], old["count"], "téléchargements")
    if not args.supprimer:
        print("Contrôle terminé. Aucune suppression.")
        return
    require(input("Pour confirmer le retrait de cette publication, recopiez son étiquette puis Entrée. ") == tag,
            "Annulation")
    require((datetime.now(timezone.utc) - datetime.fromisoformat(row["at"])).total_seconds() < 600,
            "Sauvegarde trop ancienne")
    stable = WEB + repo + "/releases/latest/download/module.json"
    with urlopen(stable, timeout=20) as r:
        manifest = json.load(r)
    live = collect(key, get)
    current = next(z for z in live["live"] if z["tag"] == live["latest"])
    expected = WEB + repo + "/releases/download/" + current["tag"] + "/" + current["zip"]
    require(manifest["manifest"] == stable and manifest["download"] == expected
            and manifest["version"] == current["tag"].lstrip("v"), "Manifeste incohérent")
    old = target(saved, live, tag)
    gh("api", "--method", "DELETE", f"repos/lbuisson/{repo}/releases/{int(old['release'])}")
    after = collect(key, get)
    require(after["latest"] == current["tag"] and all(z["tag"] != tag for z in after["live"]),
            "Vérifier le dépôt après retrait")
    print("Publication retirée. L’étiquette Git est conservée.")


if __name__ == "__main__":
    main()
