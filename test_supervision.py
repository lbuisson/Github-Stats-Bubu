import os
from copy import deepcopy
from datetime import datetime, timedelta
from unittest.mock import patch, Mock
from stats import MODULES, REGISTRY, analyse, WEB
from supervision import validate_manifest, disappearances, fingerprint
from nettoyage_workflow import candidates, plan, authorize, execute
from test_fixtures import FixtureTestCase, release, synthetic_row


class SupervisionTests(FixtureTestCase):
    def setUp(self):
        super().setUp()
        self.row = synthetic_row()
        self.key = "dices"
        self.snap = self.row["modules"][self.key]
        self.current = self.snap["live"][0]
        self.repo = MODULES[self.key][1]
        self.stable = WEB + self.repo + "/releases/latest/download/module.json"
        self.manifest = {
            "id": REGISTRY[self.key]["id_foundry"], "version": self.current["tag"].lstrip("v"),
            "manifest": self.stable,
            "download": WEB + self.repo + "/releases/download/" + self.current["tag"] + "/" + self.current["zip"],
            "compatibility": {"minimum": "14"},
        }
        self.snap["live"].append(release(self.key, "v1.0.0", 11, 12, 17))
        self.now = datetime.fromisoformat(self.row["at"]) + timedelta(seconds=2)

    def test_manifest(self):
        fetch = Mock(return_value=self.manifest)
        self.assertEqual(validate_manifest(self.key, self.snap, fetch)["etat"], "OK")
        fetch.assert_called_once_with(self.stable)

    def test_manifeste_main_verifie_les_deux_sources(self):
        main = f"https://raw.githubusercontent.com/lbuisson/{self.repo}/main/module.json"
        self.manifest["manifest"] = main
        fetch = Mock(return_value=self.manifest)
        with self.assertRaises(ValueError):
            validate_manifest(self.key, self.snap, fetch)
        fetch.assert_called_once_with(self.stable)
        REGISTRY[self.key]["manifeste_main"] = True
        fetch.reset_mock()
        self.assertEqual(validate_manifest(self.key, self.snap, fetch)["manifest"], main)
        self.assertEqual([c.args[0] for c in fetch.call_args_list], [self.stable, main])
        fetch.side_effect = [self.manifest, dict(self.manifest, version="0.0.1")]
        with self.assertRaisesRegex(ValueError, "différents"):
            validate_manifest(self.key, self.snap, fetch)

    def test_manifeste_main_refuse_autre_depot_ou_branche(self):
        REGISTRY[self.key]["manifeste_main"] = True
        for path in ("Autre/main", self.repo + "/dev"):
            with self.subTest(path=path):
                self.manifest["manifest"] = f"https://raw.githubusercontent.com/lbuisson/{path}/module.json"
                fetch = Mock(return_value=self.manifest)
                with self.assertRaises(ValueError):
                    validate_manifest(self.key, self.snap, fetch)
                fetch.assert_called_once_with(self.stable)

    def test_manifest_zip_invalide(self):
        self.manifest["download"] = "https://example.com/archive.zip"
        with self.assertRaises(ValueError):
            validate_manifest(self.key, self.snap, lambda _: self.manifest)

    def test_manifest_id_invalide(self):
        self.manifest["id"] = "autre"
        with self.assertRaises(ValueError):
            validate_manifest(self.key, self.snap, lambda _: self.manifest)

    def test_manifest_version_invalide(self):
        self.manifest["version"] = "0.0.1"
        with self.assertRaises(ValueError):
            validate_manifest(self.key, self.snap, lambda _: self.manifest)

    def test_disparition(self):
        modified = deepcopy(self.row["modules"])
        modified[self.key]["live"].pop()
        lost = disappearances(self.row["modules"], modified)
        self.assertEqual(lost[0]["last_count"], 17)
        self.assertEqual(disappearances(self.row["modules"], modified, lost), [])

    def test_poll_ignore_compteurs(self):
        new = deepcopy(self.row["modules"])
        new[self.key]["live"][0]["count"] += 1
        self.assertEqual(fingerprint(new), fingerprint(self.row["modules"]))

    def test_poll_detecte_remplacement_zip(self):
        new = deepcopy(self.row["modules"])
        new[self.key]["live"][0]["asset"] = 4321
        self.assertNotEqual(fingerprint(new), fingerprint(self.row["modules"]))

    def test_retention_defaut(self):
        keep, eligible = candidates(self.snap)
        self.assertEqual(len(keep), 2)
        self.assertEqual(eligible, [])

    def test_retention_un(self):
        keep, eligible = candidates(self.snap, 1)
        self.assertEqual(keep[0]["tag"], self.snap["latest"])
        self.assertEqual(eligible[0]["tag"], "v1.0.0")

    def test_retention_une_seule_version(self):
        self.snap["live"].pop()
        for retain in (1, 2, 3):
            with self.subTest(retain=retain):
                keep, eligible = candidates(self.snap, retain)
                self.assertEqual([z["tag"] for z in keep], [self.snap["latest"]])
                self.assertEqual(eligible, [])

    def test_retention_plusieurs_versions(self):
        # Une publication supplémentaire ne change pas les règles de rétention.
        # Versions volontairement désordonnées et à deux chiffres.
        self.snap["latest"] = "v1.10.0"
        self.snap["live"].extend([
            release(self.key, "v1.10.0", 301, 401, 2),
            release(self.key, "v1.2.0", 302, 402, 3),
        ])
        ordered = ["v1.10.0", "v1.2.0", "v1.1.0", "v1.0.0"]
        for retain in (1, 2, 3):
            with self.subTest(retain=retain):
                keep, eligible = candidates(self.snap, retain)
                self.assertEqual([z["tag"] for z in keep], ordered[:retain])
                self.assertEqual([z["tag"] for z in eligible], ordered[retain:])
                for tag in ordered[:retain]:
                    with self.assertRaises(ValueError):
                        plan(self.key, tag, retain, self.row)
                for tag in ordered[retain:]:
                    self.assertEqual(plan(self.key, tag, retain, self.row)["tag"], tag)

    def test_publication_apres_checkpoint_refusee(self):
        p = deepcopy(plan(self.key, "v1.0.0", 1, self.row))
        self.snap["latest"] = "v1.2.0"
        self.snap["live"].append(release(self.key, "v1.2.0", 303, 403, 0))
        with self.assertRaisesRegex(ValueError, "Latest a changé"):
            authorize(p, "SUPPRIMER " + self.repo + " v1.0.0",
                      self.snap, self.now, lambda _: self.manifest)

    def test_protection_latest(self):
        with self.assertRaises(ValueError):
            plan(self.key, self.snap["latest"], 1, self.row)

    def test_latest_incoherent(self):
        x = deepcopy(self.snap)
        x["latest"] = "v1.0.0"
        with self.assertRaises(ValueError):
            candidates(x, 1)

    def test_plan_protege_precedente(self):
        with self.assertRaises(ValueError):
            plan(self.key, "v1.0.0", 2, self.row)

    def test_confirmation(self):
        p = plan(self.key, "v1.0.0", 1, self.row)
        correct = "SUPPRIMER " + self.repo + " v1.0.0"
        self.assertEqual(authorize(p, correct, self.snap, self.now, lambda _: self.manifest)["asset"], 12)
        with self.assertRaises(ValueError):
            authorize(p, "", self.snap, self.now, lambda _: self.manifest)

    def test_checkpoint_expire(self):
        p = plan(self.key, "v1.0.0", 1, self.row)
        with self.assertRaises(ValueError):
            authorize(p, "SUPPRIMER " + self.repo + " v1.0.0", self.snap,
                      self.now + timedelta(minutes=11), lambda _: self.manifest)

    def test_compteur_cible_change(self):
        p = deepcopy(plan(self.key, "v1.0.0", 1, self.row))
        self.snap["live"][-1]["count"] += 1
        with self.assertRaises(ValueError):
            authorize(p, "SUPPRIMER " + self.repo + " v1.0.0", self.snap, self.now, lambda _: self.manifest)

    def test_simulation_ne_supprime_pas(self):
        with patch.dict(os.environ, {"GITHUB_REF": "refs/heads/main",
                                     "GITHUB_REPOSITORY": "lbuisson/Github-Stats-Bubu",
                                     "CLEAN_MODE": "simulation"}), patch("nettoyage_workflow.subprocess.run") as delete:
            with self.assertRaises(ValueError):
                execute()
            delete.assert_not_called()

    def test_secret_absent_ne_supprime_pas(self):
        with patch.dict(os.environ, {"GITHUB_REF": "refs/heads/main",
                                     "GITHUB_REPOSITORY": "lbuisson/Github-Stats-Bubu",
                                     "CLEAN_MODE": "supprimer", "GH_TOKEN": "lecture-test",
                                     "CLEANUP_TOKEN": ""}), patch("nettoyage_workflow.subprocess.run") as delete:
            with self.assertRaises(ValueError):
                execute()
            delete.assert_not_called()

    def test_nouveau_jeu_pas_de_fausse_croissance(self):
        first = synthetic_row()
        second = deepcopy(first)
        second["at"] = (datetime.fromisoformat(first["at"]) + timedelta(days=1)).isoformat()
        second["modules"]["futur"] = {"latest": "v1.0.0", "stars": 2, "live": [
            {"tag": "v1.0.0", "release": 10101, "asset": 20202, "zip": "Futur-1.0.0.zip", "count": 20}]}
        third = deepcopy(second)
        third["at"] = (datetime.fromisoformat(second["at"]) + timedelta(days=1)).isoformat()
        third["modules"]["futur"]["live"][0]["count"] += 3
        with patch.dict(MODULES, {"futur": ("Futur", "Futur", "Futur", "#ffffff")}):
            _, days, delta, _, recent = analyse([first, second, third])
            self.assertEqual(days[max(days)]["futur"], 23)
            self.assertEqual(delta[sorted(days)[1]]["futur"], 0)
            self.assertEqual(recent["futur"], 3)
            del third["modules"]["futur"]
            with self.assertRaises(ValueError):
                analyse([first, second, third])
