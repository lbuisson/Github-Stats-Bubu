"""Plan de nettoyage à sélection unique, sans suppression par défaut."""
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from stats import MODULES, VERSION, collect, require, read_history, run
from supervision import validate_manifest, RETIREMENTS, write_jsonl

PLAN = Path("plan-nettoyage.json")


def version(tag):
    match = VERSION.fullmatch(tag)
    require(match, "Version invalide")
    return tuple(map(int, match[1].split(".")))


def candidates(snapshot, retain=2):
    require(retain in (1, 2, 3), "Rétention invalide")
    live = sorted(snapshot["live"], key=lambda z: version(z["tag"]), reverse=True)
    require(live and live[0]["tag"] == snapshot["latest"], "Latest n’est pas la version stable la plus récente")
    require(len({version(z["tag"]) for z in live}) == len(live), "Ambiguïté de versions")
    return live[:retain], live[retain:]


def plan(key, tag, retain, row):
    require(key in MODULES, "Module inconnu")
    protected, eligible = candidates(row["modules"][key], retain)
    if tag:
        require(any(z["tag"] == tag for z in eligible), "Version absente ou protégée")
    return {"module": key, "retain": retain, "tag": tag, "at": row["at"],
            "protected": protected, "eligible": eligible,
            "latest": row["modules"][key]["latest"]}


def authorize(p, confirmation, live, now, fetch=None):
    key, tag = p["module"], p["tag"]
    require(tag and confirmation == "SUPPRIMER " + MODULES[key][1] + " " + tag,
            "Confirmation exacte requise")
    age = (now - datetime.fromisoformat(p["at"])).total_seconds()
    require(0 <= age < 600, "Sauvegarde expirée")
    protected, eligible = candidates(live, p["retain"])
    require(live["latest"] == p["latest"], "Latest a changé")
    # Les téléchargements supplémentaires sur la version actuelle ne bloquent pas.
    signature = lambda z: (z["tag"], z["release"], z["asset"], z["zip"])
    require([signature(z) for z in protected] == [signature(z) for z in p["protected"]],
            "Versions protégées modifiées")
    old = next((z for z in eligible if z["tag"] == tag), None)
    require(old is not None and old in p["eligible"], "Version cible ou compteur modifié")
    validate_manifest(key, live, **({"fetch": fetch} if fetch else {}))
    return old


def make_plan():
    key = os.environ["CLEAN_MODULE"]
    tag = os.getenv("CLEAN_TAG", "").strip()
    retain = int(os.environ["CLEAN_RETAIN"])
    row = read_history()[-1]
    require(row["reason"] == "avant-nettoyage" and row["run"] == os.environ["GITHUB_RUN_ID"],
            "Sauvegarde du traitement introuvable")
    p = plan(key, tag, retain, row)
    PLAN.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["## Plan de nettoyage (aucune suppression à ce stade)",
             f"- Module : {MODULES[key][1]}", f"- Versions à garder : {retain}",
             "- Protégées : " + ", ".join(z["tag"] for z in p["protected"]),
             "- Supprimables : " + (", ".join(f"{z['tag']} ({z['count']} ZIP)" for z in p["eligible"]) or "aucune"),
             "- Cible : " + (tag or "aucune")]
    if tag:
        lines.append("- Confirmation à saisir : `SUPPRIMER " + MODULES[key][1] + " " + tag + "`")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
        print("\n".join(lines), file=f)
    print("\n".join(lines))


def execute():
    require(os.getenv("GITHUB_REF") == "refs/heads/main", "Branche interdite")
    require(os.getenv("GITHUB_REPOSITORY") == "lbuisson/Github-Stats-Bubu", "Dépôt interdit")
    require(os.getenv("CLEAN_MODE") == "supprimer", "Simulation : suppression interdite")
    require(os.getenv("GH_TOKEN"), "Configurer le secret POLARIS_CLEANUP_TOKEN")
    p = json.loads(PLAN.read_text())
    row = read_history()[-1]
    require(plan(p["module"], p["tag"], p["retain"], row) == p, "Plan divergent")
    # Relecture du checkpoint distant (réalisée par le workflow avant cette étape).
    require(os.getenv("CHECKPOINT_OK") == "true", "Checkpoint distant non vérifié")
    key = p["module"]
    # Lecture publique : ne pas transmettre le jeton de suppression aux lectures.
    token = os.environ.pop("GH_TOKEN")
    try:
        old = authorize(p, os.environ["CLEAN_CONFIRM"], collect(key), datetime.now(timezone.utc))
    finally:
        os.environ["GH_TOKEN"] = token
    repo = MODULES[key][1]
    # Seul appel d'écriture sur un module, limité à la publication explicitement confirmée.
    subprocess.run(["gh", "api", "--method", "DELETE",
                    f"repos/lbuisson/{repo}/releases/{int(old['release'])}"], check=True)
    # Ce journal ne contient aucun secret ; le checkpoint est déjà durable.
    write_jsonl(RETIREMENTS, dict(module=key, tag=p["tag"], release=old["release"],
        asset=old["asset"], count=old["count"], at=datetime.now(timezone.utc).isoformat(),
        run=os.environ["GITHUB_RUN_ID"]))
    os.environ.pop("GH_TOKEN", None)
    after = collect(key)
    require(after["latest"] == p["latest"] and all(z["asset"] != old["asset"] for z in after["live"]),
            "Contrôle après suppression en échec")
    validate_manifest(key, after)
    print("Publication retirée ; étiquette Git conservée.")


if __name__ == "__main__":
    import sys
    require(len(sys.argv) == 2 and sys.argv[1] in ("plan", "execute"), "Commande invalide")
    (make_plan if sys.argv[1] == "plan" else execute)()
