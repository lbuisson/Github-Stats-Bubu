"""Contrôles préalables, sans accès au secret de nettoyage."""
import json
import os
import re
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from stats import require, read_history, MODULES, api
from supervision import read_jsonl, disappearances, RETIREMENTS
from integrite import verify

PLANS = Path("plans")


def expiration(today):
    raw = os.getenv("CLEANUP_EXPIRES", "")
    if not raw:
        return None
    return (date.fromisoformat(raw) - today).days


def audit():
    rules = api("Github-Stats-Bubu/rules/branches/main")
    missing = {"deletion", "non_fast_forward"} - {rule["type"] for rule in rules}
    days = expiration(datetime.now(timezone.utc).date())
    warnings = []
    if missing:
        warnings.append("Règles absentes sur main – " + ", ".join(sorted(missing)))
    if days is None:
        warnings.append("Échéance du jeton de nettoyage non renseignée.")
    elif days <= 7:
        warnings.append(f"Renouveler le jeton de nettoyage (échéance dans {days} j).")
    for item in warnings:
        print("::warning::" + item)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as out:
            print("### Sécurité", *(warnings or ["Règles présentes et échéance déclarée à plus de sept jours."]),
                  sep="\n\n", file=out)


def supervision():
    from dashboard import badge_errors
    rows = read_history()
    age = datetime.now(timezone.utc) - datetime.fromisoformat(rows[-1]["at"])
    require(timedelta(0) <= age <= timedelta(hours=48), "Relevé absent depuis 48 h ou horloge incorrecte")
    errors = badge_errors(rows)
    require(not errors, "Badges incohérents – " + ", ".join(errors))
    require(not unresolved(rows), "Disparition de ZIP non confirmée")


def unresolved(rows):
    # Une absence antérieure ne disparaît pas du contrôle au relevé suivant.
    history = {key: {} for key in MODULES}
    for row in rows:
        for key, module in row["modules"].items():
            for z in module["live"]:
                history[key][z["asset"]] = z
    known = {k: {"live": list(z.values())} for k, z in history.items()}
    return disappearances(known, rows[-1]["modules"], read_jsonl(RETIREMENTS))


def record_simulation():
    from nettoyage_workflow import PLAN, plan
    verify()
    run = os.environ["GITHUB_RUN_ID"]
    require(os.getenv("CLEAN_MODE") == "simulation" and run.isdecimal(), "Simulation requise")
    row = read_history()[-1]
    require(row["reason"] == "avant-nettoyage" and row["run"] == run, "Checkpoint absent")
    p = plan(os.environ["CLEAN_MODULE"], os.getenv("CLEAN_TAG", "").strip(),
             int(os.environ["CLEAN_RETAIN"]), row)
    require(json.loads(PLAN.read_bytes()) == p, "Simulation divergente")
    if p["eligible"]:
        PLANS.mkdir(exist_ok=True)
        with (PLANS / (run + ".json")).open("x") as f:
            print(json.dumps(p, sort_keys=True), file=f)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            print(f"Identifiant de simulation à reporter dans le formulaire **{run}** (24 h).", file=f)


def validate_simulation(p, now):
    from nettoyage_workflow import plan
    verify()
    days = expiration(now.date())
    require(days is not None and days > 0, "Échéance du jeton absente ou atteinte")
    require(os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch", "Déclenchement manuel requis")
    run = os.getenv("CLEAN_SIMULATION", "")
    require(re.fullmatch("[0-9]+", run) and run != os.environ["GITHUB_RUN_ID"], "Simulation préalable requise")
    require(p["retain"] >= 2 and (p["module"], p["tag"], str(p["retain"])) ==
            (os.getenv("CLEAN_MODULE"), os.getenv("CLEAN_TAG"), os.getenv("CLEAN_RETAIN")),
            "Sélection différente du formulaire ou rétention trop faible")
    rows = read_history()
    require(not unresolved(rows), "Disparition non confirmée")
    prior = json.loads((PLANS / (run + ".json")).read_bytes())
    match = [r for r in rows if r["run"] == run and r["reason"] == "avant-nettoyage"]
    require(len(match) == 1 and prior == plan(p["module"], prior["tag"], p["retain"], match[0]),
            "Plan de simulation non vérifié")
    require(timedelta(0) <= now - datetime.fromisoformat(prior["at"]) < timedelta(days=1),
            "Simulation expirée")
    require(prior["tag"] in ("", p["tag"]) and prior["latest"] == p["latest"], "Cible ou Latest modifié")
    compare_inventory(prior, p["protected"], p["eligible"], p["tag"])


def compare_inventory(p, protected, eligible, tag):
    for group, current in (("protected", protected), ("eligible", eligible)):
        require(len(p[group]) == len(current), "Inventaire modifié")
        for a, b in zip(p[group], current):
            require(dict(a, count=b["count"]) == b and a["count"] <= b["count"]
                    and (b["tag"] != tag or b["count"] == a["count"]), "Publication ou compteur modifié")


if __name__ == "__main__":
    import sys
    {"audit": audit, "simulation": record_simulation, "supervision": supervision}[sys.argv[1]]()
