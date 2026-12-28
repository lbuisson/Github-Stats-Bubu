"""Simulations isolées. Aucun appel réseau, aucun retrait réel."""
import json
import os
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from subprocess import CalledProcessError
from tempfile import TemporaryDirectory
from unittest.mock import call, patch
from urllib.error import HTTPError

import nettoyage_workflow as workflow
from stats import MODULES, analyse
from supervision import read_jsonl
from test_fixtures import FixtureTestCase, release, synthetic_row


class RetraitTests(FixtureTestCase):
    def setUp(self):
        super().setUp()
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        enter = self.stack.enter_context
        enter(redirect_stdout(StringIO()))
        folder = Path(enter(TemporaryDirectory()))
        self.journal = folder / "retraits.jsonl"
        plan_path = folder / "plan.json"
        self.row = synthetic_row()
        self.row.update(at=datetime.now(timezone.utc).isoformat(), reason="avant-nettoyage", run="42")
        self.before = self.row["modules"]["dices"]
        self.old = release("dices", "v1.0.0", 11, 12, 17)
        self.before["live"].extend([release("dices", "v1.0.1", 13, 14, 2), self.old])
        self.after = deepcopy(self.before)
        self.after["live"].pop()
        self.after["live"].reverse()
        self.after["live"][1]["count"] += 1
        self.plan = workflow.plan("dices", "v1.0.0", 2, self.row)
        plan_path.write_text(json.dumps(self.plan))
        enter(patch.dict(os.environ, {
            "GITHUB_REF": "refs/heads/main", "GITHUB_REPOSITORY": "lbuisson/Github-Stats-Bubu",
            "CLEAN_MODE": "supprimer", "CLEAN_CONFIRM": "SUPPRIMER " + MODULES["dices"][1] + " v1.0.0",
            "GITHUB_RUN_ID": "42", "GITHUB_RUN_ATTEMPT": "1", "CHECKPOINT_OK": "true",
            "CLEANUP_TOKEN": "fictif-retrait", "GH_TOKEN": "fictif-lecture",
        }, clear=True))
        enter(patch.object(workflow, "PLAN", plan_path))
        enter(patch.object(workflow, "RETIREMENTS", self.journal))
        enter(patch.object(workflow, "read_history", return_value=[self.row]))
        self.validation = enter(patch.object(workflow, "validate_simulation"))
        self.delete = enter(patch("nettoyage_workflow.subprocess.run"))
        self.sleep = enter(patch("nettoyage_workflow.time.sleep"))
        self.manifest = enter(patch.object(workflow, "validate_manifest"))
        self.read = enter(patch.object(workflow, "collect"))

    def test_succes_immediat(self):
        self.read.side_effect = [self.before, self.after]
        workflow.execute()
        self.delete.assert_called_once()
        self.sleep.assert_not_called()
        self.assertEqual(self.manifest.call_count, 2)
        self.assertEqual(read_jsonl(self.journal)[0]["count"], 17)

    def test_retard_de_propagation_et_jetons(self):
        snapshots = iter([self.before] * 6 + [self.after])

        def read(key):
            self.assertEqual(os.environ["GH_TOKEN"], "fictif-lecture")
            self.assertNotIn("CLEANUP_TOKEN", os.environ)
            return next(snapshots)

        self.read.side_effect = read
        workflow.execute()
        self.assertEqual(self.sleep.call_args_list, [call(i) for i in (2, 4, 8, 16, 30)])
        self.delete.assert_called_once()
        args, kwargs = self.delete.call_args
        self.assertEqual(args[0], ["gh", "api", "--method", "DELETE", "repos/lbuisson/Test-Des/releases/11"])
        self.assertEqual(kwargs["env"]["GH_TOKEN"], "fictif-retrait")
        self.assertTrue(kwargs["check"])
        self.assertEqual(len(read_jsonl(self.journal)), 1)
        self.manifest.assert_called_with("dices", self.after)

    def test_retard_persistant_signale_sans_second_retrait(self):
        self.read.return_value = self.before
        with self.assertRaisesRegex(ValueError, "toujours visible"):
            workflow.execute()
        self.assertEqual(self.read.call_count, 7)
        self.delete.assert_called_once()
        self.assertEqual(len(read_jsonl(self.journal)), 1)

    def test_derive_des_versions_et_compteurs(self):
        for field, value in (("tag", "v1.0.2"), ("release", 213), ("asset", 214),
                             ("zip", "autre.zip"), ("count", 0)):
            with self.subTest(field=field):
                stale = deepcopy(self.before)
                stale["live"][1][field] = value
                self.read.return_value = stale
                with self.assertRaises(ValueError):
                    workflow.verify_removal("dices", self.before, self.old)
                self.sleep.assert_not_called()

    def test_latest_modifie(self):
        self.read.return_value = dict(self.after, latest="v2.0.0")
        with self.assertRaisesRegex(ValueError, "Latest"):
            workflow.verify_removal("dices", self.before, self.old)
        self.sleep.assert_not_called()

    def test_cible_remplacee_ou_compteur_change(self):
        for field in ("asset", "release", "count"):
            with self.subTest(field=field):
                stale = deepcopy(self.before)
                stale["live"][-1][field] += 1
                self.read.return_value = stale
                with self.assertRaises(ValueError):
                    workflow.verify_removal("dices", self.before, self.old)
                self.sleep.assert_not_called()

    def test_manifeste_invalide_apres_retrait(self):
        self.read.side_effect = [self.before, self.after]
        self.manifest.side_effect = [None, ValueError("manifeste incohérent")]
        with self.assertRaisesRegex(ValueError, "manifeste"):
            workflow.execute()
        self.delete.assert_called_once()
        self.sleep.assert_not_called()

    def test_relance_interdite(self):
        os.environ["GITHUB_RUN_ATTEMPT"] = "2"
        with self.assertRaisesRegex(ValueError, "Relance destructive"):
            workflow.execute()
        self.delete.assert_not_called()

    def test_retrait_deja_enregistre(self):
        self.read.return_value = self.before
        workflow.write_jsonl(self.journal, dict(module="dices", release=11, asset=12))
        with self.assertRaisesRegex(ValueError, "déjà enregistré"):
            workflow.execute()
        self.delete.assert_not_called()

    def test_refus_lecture_avant_suppression(self):
        self.read.side_effect = HTTPError("https://example.invalid", 403, "quota", {}, None)
        with self.assertRaises(HTTPError):
            workflow.execute()
        self.delete.assert_not_called()
        self.assertFalse(self.journal.exists())

    def test_echec_commande_non_rejouee(self):
        self.read.return_value = self.before
        self.delete.side_effect = CalledProcessError(1, ["gh"])
        with self.assertRaises(CalledProcessError):
            workflow.execute()
        self.delete.assert_called_once()
        self.assertFalse(self.journal.exists())

    def test_cumul_apres_retrait(self):
        row = deepcopy(self.row)
        row["at"] = (datetime.fromisoformat(self.row["at"]) + timedelta(seconds=1)).isoformat()
        row["modules"]["dices"] = self.after
        ledger, totals, _, _, rolling = analyse([self.row, row])
        self.assertEqual(ledger["dices"][12]["count"], 17)
        self.assertEqual(totals[max(totals)]["dices"], 25)
        self.assertEqual(rolling["dices"], 1)
