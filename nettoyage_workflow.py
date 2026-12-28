"""Plan de nettoyage à sélection unique, sans suppression par défaut."""
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from stats import MODULES, CENTRES, VERSION, collect, require, read_history
from supervision import validate_manifest, RETIREMENTS, read_jsonl, write_jsonl

from securite import compare_inventory, validate_simulation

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
    compare_inventory(p, protected, eligible, tag)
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


# Après un retrait accepté, GitHub peut encore retourner l'ancienne liste.
# Seules les lectures sont répétées, jamais la commande de suppression.
READ_DELAYS = (0, 2, 4, 8, 16, 30)


def verify_removal(key, before, old):
    def signature(z):
        return z["tag"], z["release"], z["asset"], z["zip"]

    expected = {signature(z): z["count"] for z in before["live"] if z != old}
    require(old in before["live"] and old["tag"] != before["latest"],
            "Cible de contrôle incohérente")
    for attempt, delay in enumerate(READ_DELAYS, 1):
        if delay:
            print(f"Nouvelle lecture dans {delay} s ({attempt}/{len(READ_DELAYS)}).")
            time.sleep(delay)
        after = collect(key)
        require(after["latest"] == before["latest"], "Latest a changé après le retrait")
        seen = {signature(z): z["count"] for z in after["live"]}
        pending = seen.pop(signature(old), None)
        require(seen.keys() == expected.keys(),
                "Publication remplacée, inattendue ou manquante après le retrait")
        require(all(seen[s] >= n for s, n in expected.items()),
                "Baisse de compteur sur une version conservée")
        if pending is None:
            validate_manifest(key, after)
            print(f"Retrait et manifeste vérifiés à la lecture {attempt}.")
            return after
        require(pending == old["count"], "Compteur de la cible modifié après le retrait")
        print("La publication retirée figure encore dans la réponse de GitHub.")
    raise ValueError("Retrait accepté mais toujours visible après six lectures. "
                     "Vérifier le relevé suivant sans relancer la suppression.")


def execute():
    require(os.getenv("GITHUB_REF") == "refs/heads/main", "Branche interdite")
    require(os.getenv("GITHUB_REPOSITORY") in CENTRES, "Dépôt interdit")
    require(os.getenv("CLEAN_MODE") == "supprimer", "Simulation : suppression interdite")
    require(os.getenv("GITHUB_RUN_ATTEMPT", "1") == "1",
            "Relance destructive interdite. Vérifier le retrait puis refaire une simulation.")
    token = os.environ.pop("CLEANUP_TOKEN", "")
    require(token, "Configurer le secret POLARIS_CLEANUP_TOKEN")
    require(os.getenv("GH_TOKEN") and os.environ["GH_TOKEN"] != token,
            "Jeton GitHub distinct requis pour les lectures")
    p = json.loads(PLAN.read_text())
    row = read_history()[-1]
    run_id = os.environ["GITHUB_RUN_ID"]
    require(row["reason"] == "avant-nettoyage" and row["run"] == run_id,
            "Checkpoint d’une autre exécution")
    require(plan(p["module"], p["tag"], p["retain"], row) == p, "Plan divergent")
    require(os.getenv("CHECKPOINT_OK") == "true", "Checkpoint distant non vérifié")
    validate_simulation(p, datetime.now(timezone.utc))
    key = p["module"]
    before = collect(key)
    old = authorize(p, os.environ["CLEAN_CONFIRM"], before, datetime.now(timezone.utc))
    require(not any(r["module"] == key and
                    (r["release"] == old["release"] or r["asset"] == old["asset"])
                    for r in read_jsonl(RETIREMENTS)), "Retrait déjà enregistré")
    repo = MODULES[key][1]
    # Seul le processus de suppression reçoit le jeton dédié. Aucun nouvel essai.
    subprocess.run(["gh", "api", "--method", "DELETE",
                    f"repos/lbuisson/{repo}/releases/{int(old['release'])}"],
                   check=True, env={**os.environ, "GH_TOKEN": token})
    write_jsonl(RETIREMENTS, dict(module=key, tag=p["tag"], release=old["release"],
        asset=old["asset"], count=old["count"], at=datetime.now(timezone.utc).isoformat(),
        run=run_id))
    verify_removal(key, before, old)
    print("Publication retirée, étiquette Git conservée.")


if __name__ == "__main__":
    import sys
    require(len(sys.argv) == 2 and sys.argv[1] in ("plan", "execute"), "Commande invalide")
    (make_plan if sys.argv[1] == "plan" else execute)()
