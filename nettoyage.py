"""Compatibilité avec la commande historique : simulation locale uniquement."""
import argparse
from stats import MODULES, collect, require
from nettoyage_workflow import candidates
from supervision import validate_manifest


def target(snapshot, now, tag):
    from nettoyage_workflow import version
    require(version(tag) < version(now["latest"]), "Seule une ancienne version peut être retirée")
    require(snapshot["latest"] == now["latest"], "La version actuelle a changé")
    old = next((z for z in now["live"] if z["tag"] == tag), None)
    require(old and old in snapshot["live"], "ZIP absent ou compteur modifié depuis la sauvegarde")
    return old


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", choices=MODULES)
    parser.add_argument("tag", nargs="?")
    parser.add_argument("--conserver", type=int, choices=[1, 2, 3], default=2)
    args = parser.parse_args()
    snapshot = collect(args.module)
    validate_manifest(args.module, snapshot)
    keep, eligible = candidates(snapshot, args.conserver)
    print("Protégées :", [z["tag"] for z in keep])
    print("Supprimables :", [z["tag"] for z in eligible])
    if args.tag:
        require(any(z["tag"] == args.tag for z in eligible), "Version absente ou protégée")
    print("Simulation uniquement. Utiliser Actions > Nettoyage sécurisé Bubu pour supprimer.")


if __name__ == "__main__":
    main()
