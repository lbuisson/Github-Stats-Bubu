"""Ne traiter que les tickets créés par ce workflow et identifiés explicitement."""
import json
import os
import subprocess
import sys


def gh(*args):
    return subprocess.check_output(["gh", "api", *args], text=True)


def owned(issues, marker):
    return [i["number"] for i in issues if "pull_request" not in i
            and i["user"]["login"] == "github-actions[bot]"
            and (i.get("body") or "").split("\n", 1)[0] == marker]


def recovered(run):
    from dashboard import badge_errors
    from integrite import verify
    from securite import unresolved
    from stats import read_history, MODULES
    from supervision import load_health
    verify()
    rows = read_history()
    last, health = rows[-1], load_health()
    return (last["run"] == run and health and health["at"] == last["at"]
            and not health["anomalies"] and not unresolved(rows) and not badge_errors(rows)
            and set(health["modules"]) == set(MODULES)
            and all(m["etat"] == "OK" and m["version"] == last["modules"][k]["latest"]
                    for k, m in health["modules"].items()))


def manage(scope, action):
    if scope not in ("collecte", "audit", "nettoyage") or action not in ("ouvrir", "verifier", "retablir"):
        raise ValueError("Commande invalide")
    repo = os.environ["GITHUB_REPOSITORY"]
    run = os.environ["GITHUB_RUN_ID"]
    if repo != "lbuisson/Github-Stats-Bubu" or not run.isdecimal():
        raise ValueError("Contexte invalide")
    base = f"repos/{repo}/issues"
    marker = f"<!-- supervision-bubu:{scope}:v1 -->"
    url = f"https://github.com/{repo}/actions/runs/{run}"
    pages = json.loads(gh("--paginate", "--slurp", base + "?state=open&per_page=100"))
    numbers = owned((i for page in pages for i in page), marker)
    if action == "verifier":
        print("true" if numbers else "false")
    elif action == "ouvrir" and not numbers:
        body = f"{marker}\nContrôle à examiner – [exécution GitHub Actions]({url})."
        gh(base, "-f", f"title=Alerte de supervision Github-Stats-Bubu · {scope}", "-f", "body=" + body)
    elif action == "retablir" and numbers and scope != "nettoyage":
        if scope == "collecte" and not recovered(run):
            print("Alerte conservée en attente d’un relevé entièrement vérifié.")
            return
        for number in numbers:
            target = f"{base}/{number}"
            gh(target + "/comments", "-f", f"body=Rétablissement vérifié par [cette exécution]({url}).")
            gh(target, "--method", "PATCH", "-f", "state=closed", "-f", "state_reason=completed")


if __name__ == "__main__":
    manage(*sys.argv[1:])
