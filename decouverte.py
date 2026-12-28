"""Inventaire en lecture seule des modules candidats. Le registre reste manuel."""
import json
import os
import re
from urllib.error import HTTPError
from pathlib import Path
from stats import OWNER, REGISTRY, VERSION, WEB, api, github, collect_repo, require
from supervision import fetch_manifest


def public_repos(get=github):
    page = 1
    while True:
        batch = get(f"users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        require(isinstance(batch, list), "Liste des dépôts illisible")
        for item in batch:
            name = item["name"]
            if (item.get("private") is False and item.get("visibility") == "public"
                    and item.get("full_name") == OWNER + "/" + name
                    and not any(item.get(k) for k in ("fork", "archived", "disabled"))
                    and re.fullmatch(r"[A-Za-z0-9._-]+", name) and name not in (".", "..")
                    and name.lower() != "github-stats-bubu"
                    and all(m["depot"].lower() != name.lower() for m in REGISTRY.values())):
                yield name
        if len(batch) < 100:
            break
        page += 1


def candidate(repo, get=api, fetch=fetch_manifest):
    try:
        current = get(repo + "/releases/latest")
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    tag = current["tag_name"]
    match = VERSION.fullmatch(tag)
    assets = {a["name"]: a for a in current["assets"] if a["state"] == "uploaded"}
    if not match or "module.json" not in assets or current["draft"] or current["prerelease"]:
        return None
    stable = WEB + repo + "/releases/latest/download/module.json"
    manifest = fetch(stable)
    identifier = manifest.get("id", "")
    require(re.fullmatch(r"[A-Za-z0-9._-]+", identifier) and
            all(identifier != m["id_foundry"] for m in REGISTRY.values()), "Identifiant incorrect")
    require(manifest["manifest"] == stable and manifest["version"] == match[1]
            and isinstance(manifest["compatibility"], dict) and manifest["compatibility"].get("minimum"),
            "Manifeste incompatible")
    base = WEB + repo + "/releases/download/" + tag + "/"
    name = manifest["download"].removeprefix(base)
    pattern = r"([A-Za-z0-9._-]+)-" + re.escape(match[1]) + r"\.zip"
    prefix = re.fullmatch(pattern, name)
    require(prefix and name in assets and assets[name]["browser_download_url"] == base + name,
            "ZIP incompatible")
    snap = collect_repo(repo, repo, prefix[1], get)
    require(snap["latest"] == tag, "Publication en cours")
    return dict(depot=repo, prefixe_zip=prefix[1], id_foundry=identifier, version=tag)


def main():
    candidates = []
    skipped = []
    for repo in public_repos():
        try:
            result = candidate(repo)
        except (ValueError, KeyError, TypeError, AttributeError):
            skipped.append(repo)
            continue
        if result:
            candidates.append(result)
    Path("candidats.json").write_text(json.dumps(candidates, indent=2) + "\n")
    lines = ["## Modules publics à valider", ""]
    for item in candidates:
        repo = item["depot"]
        lines.append(f"- [{repo}]({WEB}{repo}) · {item['version']} · "
                     f"identifiant `{item['id_foundry']}` · préfixe `{item['prefixe_zip']}`")
    if candidates:
        lines.append("\nValidation demandée au mainteneur avant ajout manuel dans modules.json.")
        print("::notice::Modules publics à valider dans le résumé.")
    else:
        lines.append("Aucun nouveau module compatible détecté.")
    if skipped:
        lines.append("\nManifestes ou publications à examiner – " + ", ".join(skipped))
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
        print("\n".join(lines), file=out)


if __name__ == "__main__":
    main()
