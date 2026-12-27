"""Données fictives, fixes et indépendantes du journal et du registre publics."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from stats import MODULES, REGISTRY
from supervision import IDS


FIXTURE_REGISTRY = {
    "calendaria": {
        "nom": "Calendrier de test", "jeu": "Jeu de test",
        "depot": "Test-Calendrier", "prefixe_zip": "test-calendrier",
        "id_foundry": "test-calendrier", "couleur": "#50decd",
    },
    "dices": {
        "nom": "Dés de test", "jeu": "Jeu de test",
        "depot": "Test-Des", "prefixe_zip": "test-des",
        "id_foundry": "test-des", "couleur": "#60b8ff",
    },
    "station": {
        "nom": "Station de test", "jeu": "Jeu de test",
        "depot": "Test-Station", "prefixe_zip": "test-station",
        "id_foundry": "test-station", "couleur": "#ffc270",
    },
}


def release(key, tag, release_id, asset_id, count):
    prefix = FIXTURE_REGISTRY[key]["prefixe_zip"]
    return dict(tag=tag, release=release_id, asset=asset_id,
                zip=f"{prefix}-{tag.removeprefix('v')}.zip", count=count)


def synthetic_row():
    """Une nouvelle copie à chaque appel ; jamais de lecture de data/releves.jsonl."""
    return dict(
        at="2026-01-01T10:00:00+00:00", reason="initial", run="",
        modules={
            key: dict(latest=tag, stars=0, live=[release(key, tag, rid, aid, count)])
            for key, tag, rid, aid, count in (
                ("calendaria", "v2.0.1", 101, 201, 1),
                ("dices", "v1.1.0", 102, 202, 5),
                ("station", "v1.1.0", 103, 203, 4),
            )
        },
    )


class FixtureTestCase(TestCase):
    def setUp(self):
        registry = deepcopy(FIXTURE_REGISTRY)
        modules = {k: (m["nom"], m["depot"], m["prefixe_zip"], m["couleur"])
                   for k, m in registry.items()}
        ids = {k: m["id_foundry"] for k, m in registry.items()}
        # Modifier les dictionnaires en place : les scripts partagent ces objets.
        for target, values in ((REGISTRY, registry), (MODULES, modules), (IDS, ids)):
            context = patch.dict(target, values, clear=True)
            context.start()
            self.addCleanup(context.stop)
