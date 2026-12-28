import os
import json
from contextlib import chdir, ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import integrite as audit
import securite
from nettoyage_workflow import plan
from test_fixtures import FixtureTestCase, synthetic_row, release


class IntegrityTests(FixtureTestCase):
    def setUp(self):
        super().setUp()
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(chdir(stack.enter_context(TemporaryDirectory())))
        Path("data").mkdir()
        Path("sauvegardes").mkdir()
        Path("plans").mkdir()
        for f in audit.LOGS:
            f.touch()
        self.now = datetime(2026, 1, 1, 11, tzinfo=timezone.utc)
        self.row = dict(synthetic_row(), reason="avant-nettoyage", run="11")
        self.row["modules"]["dices"]["live"].extend([
            release("dices", "v1.0.1", 98, 198, 5), release("dices", "v1.0.0", 97, 197, 8)])
        audit.HISTORY.write_text(json.dumps(self.row) + "\n")
        audit.checkpoint(self.row).write_text(json.dumps(self.row) + "\n")
        self.plan = plan("dices", "v1.0.0", 2, self.row)
        Path("plans/11.json").write_text(json.dumps(self.plan) + "\n")
        audit.SEAL.write_text(json.dumps(audit.inventory()))
        stack.enter_context(patch.dict(os.environ, dict(CLEAN_SIMULATION="11", GITHUB_RUN_ID="12",
            CLEAN_MODULE="dices", CLEAN_TAG="v1.0.0", CLEAN_RETAIN="2", GITHUB_EVENT_NAME="workflow_dispatch",
            CLEANUP_EXPIRES="2026-03-01"), clear=True))

    def test_troncature(self):
        audit.HISTORY.write_text("")
        with self.assertRaises(ValueError):
            audit.verify(True)

    def test_historique_reecrit(self):
        audit.HISTORY.write_text(json.dumps(self.row, indent=None, sort_keys=True) + "\n")
        with self.assertRaises(ValueError):
            audit.verify(True)

    def test_checkpoint_altere(self):
        audit.checkpoint(self.row).write_text("{}\n")
        with self.assertRaises(ValueError):
            audit.verify()

    def test_identifiant_reaffecte(self):
        self.row["modules"]["dices"]["live"][0]["asset"] = 201
        audit.checkpoint(self.row).write_text(json.dumps(self.row))
        with self.assertRaises(ValueError):
            audit.inspect([self.row])

    def test_simulation_et_expiration(self):
        securite.validate_simulation(self.plan, self.now)
        with self.assertRaisesRegex(ValueError, "expirée"):
            securite.validate_simulation(self.plan, self.now + timedelta(days=1))

    def test_blocages(self):
        for key, value in (("CLEAN_SIMULATION", ""), ("CLEAN_SIMULATION", "../11"),
                           ("CLEANUP_EXPIRES", ""), ("CLEANUP_EXPIRES", "2026-01-01"),
                           ("CLEAN_RETAIN", "1"), ("CLEAN_MODULE", "station"),
                           ("CLEAN_TAG", "v1.0.1"), ("GITHUB_EVENT_NAME", "push")):
            with self.subTest(key=key), patch.dict(os.environ, {key: value}), self.assertRaises(ValueError):
                securite.validate_simulation(self.plan, self.now)

    def test_compteur_apres_simulation(self):
        self.plan["eligible"][0]["count"] += 1
        with self.assertRaises(ValueError):
            securite.validate_simulation(self.plan, self.now)

    def test_inventaire_change(self):
        with self.assertRaises(ValueError):
            securite.compare_inventory(self.plan, self.plan["protected"], [], "v1.0.0")

    def test_ajout_module_avant_premier_releve(self):
        with patch.dict(audit.MODULES, {"nouveau": ("Test", "Test", "Test", "#123456")}):
            self.assertNotIn("nouveau", audit.verify()["totals"])

    def test_retrait_sans_checkpoint(self):
        audit.RETIREMENTS.write_text(json.dumps(dict(module="dices", run="12", at=self.row["at"])) + "\n")
        with self.assertRaisesRegex(ValueError, "sans checkpoint"):
            audit.verify(True)
