from contextlib import chdir, ExitStack, redirect_stdout
from io import StringIO
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os

import dashboard
import decouverte
import incidents
import stats
from rapports import monthly_reports
from securite import unresolved
from test_fixtures import FixtureTestCase, synthetic_row, release


class Autonomie(FixtureTestCase):
    def setUp(self):
        super().setUp()
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(chdir(self.stack.enter_context(TemporaryDirectory())))
        self.stack.enter_context(patch.dict(os.environ, {"GITHUB_REPOSITORY": stats.CENTRE,
                                                       "GITHUB_RUN_ID": "42"}, clear=True))
        self.stack.enter_context(redirect_stdout(StringIO()))
        self.row = synthetic_row()
        self.modules = self.row["modules"]

    def test_echeance_utc(self):
        t = datetime(2026, 3, 29, 21, 37, tzinfo=timezone.utc)
        self.assertTrue(stats.missed((t-timedelta(minutes=1)).isoformat(), t))
        self.assertFalse(stats.missed(t.isoformat(), t + timedelta(hours=23)))
        self.assertFalse(stats.missed((t-timedelta(days=1)).isoformat(), t-timedelta(seconds=1)))

    def test_rattrapage_une_seule_fois(self):
        stats.append(self.modules, "initial", at=self.row["at"])
        dashboard.render([self.row])
        with patch("stats.collect", side_effect=lambda k: self.modules[k]), \
             patch("supervision.check", return_value={"at": self.row["at"], "modules": {}, "anomalies": []}), \
             patch("stats.missed", side_effect=[True, False]):
            self.assertTrue(stats.run("poll"))
            self.assertFalse(stats.run("poll"))
        self.assertEqual([r["reason"] for r in stats.read_history()], ["initial", "rattrapage"])

    def test_badges_obsoletes_et_absents(self):
        dashboard.render([self.row])
        self.assertFalse(dashboard.badge_errors([self.row]))
        Path("badges/dices-version.svg").unlink()
        Path("badges/calendaria-30j.svg").write_text("ancienne valeur")
        self.assertEqual(set(dashboard.badge_errors([self.row])),
                         {"dices-version.svg", "calendaria-30j.svg"})
        stats.append(self.modules, "initial", at=self.row["at"])
        with patch("stats.collect", side_effect=lambda k: self.modules[k]), \
             patch("supervision.check", return_value={"at": self.row["at"], "modules": {}, "anomalies": []}), \
             patch("stats.missed", return_value=False):
            stats.run("poll")
        self.assertEqual(stats.read_history()[-1]["reason"], "controle")
        self.assertFalse(dashboard.badge_errors(stats.read_history()))

    def test_rapport_calendrier_et_jeux(self):
        stats.REGISTRY["station"]["jeu"] = "Second jeu"
        next_row = deepcopy(self.row)
        next_row["at"] = "2026-01-31T23:10:00+00:00"
        next_row["modules"]["station"]["live"][0]["count"] += 5
        rows = [self.row, next_row]
        _, daily, _, monthly, _ = stats.analyse(rows)
        reports = dict(monthly_reports(rows, daily, monthly))
        self.assertIn("| Second jeu | 0 | 4 | 0 |", reports["rapports/2026-01.md"])
        self.assertIn("| Second jeu | 5 | 9 | 0 |", reports["rapports/2026-02.md"])
        self.assertIn("| **Total** | 5 | 15 | 0 |", reports["rapports/2026-02.md"])

    def test_filtrage_avant_lecture_des_publications(self):
        def repo(name, **changes):
            return dict(dict(name=name, full_name="lbuisson/"+name, private=False, visibility="public"), **changes)
        page = [repo("Secret", private=True), repo("Interne", visibility="internal"), repo("Test-Des"),
                repo("Archive", archived=True), repo("Copie", fork=True), repo("Autre", full_name="autre/Autre"),
                repo("Github-Stats-Bubu"), repo("Nouveau")]
        self.assertEqual(list(decouverte.public_repos(lambda _: page)), ["Nouveau"])

    def test_candidat_sans_inscription(self):
        repo = "Nouveau"
        base = stats.WEB + repo + "/releases/"
        name = "jeu-1.0.0.zip"
        url = base + "download/v1.0.0/" + name
        asset = dict(state="uploaded", name=name, id=22, browser_download_url=url, download_count=42)
        latest = dict(tag_name="v1.0.0", draft=False, prerelease=False, id=21,
                      assets=[asset, dict(name="module.json", state="uploaded")])
        manifest = dict(version="1.0.0", manifest=base+"latest/download/module.json", download=url,
                        id="jeu-nouveau", compatibility={"minimum": "14"})
        data = {repo: dict(full_name="lbuisson/Nouveau", private=False, stargazers_count=0),
                repo+"/releases/latest": latest, repo+"/releases?per_page=100&page=1": [latest]}
        registry = deepcopy(stats.REGISTRY)
        self.assertEqual(decouverte.candidate(repo, data.get, lambda _: manifest)["prefixe_zip"], "jeu")
        self.assertEqual(registry, stats.REGISTRY)
        manifest["download"] = "https://example.org/" + name
        with self.assertRaises(ValueError):
            decouverte.candidate(repo, data.get, lambda _: manifest)

    def test_zip_disparu_plusieurs_releves(self):
        old = deepcopy(self.row)
        old["modules"]["dices"]["live"].append(release("dices", "v1.0.0", 11, 12, 4))
        self.assertEqual(unresolved([old, self.row, self.row])[0]["asset"], 12)
        self.assertFalse(unresolved([old, self.row, old]))

    def test_alerte_bot_uniquement(self):
        owned = dict(user={"login": "github-actions[bot]"}, body="<!-- supervision-bubu:collecte:v1 -->\nAlerte",
                     number=1)
        issues = [owned, dict(owned, number=2, user={"login": "humain"}),
                  dict(owned, number=3, body="Manuel"), dict(owned, number=4, pull_request={}),
                  dict(owned, number=5, body="<!-- supervision-bubu:audit:v1 -->")]
        with patch("incidents.gh", return_value=json.dumps([issues])) as gh, \
             patch("incidents.recovered", return_value=True):
            incidents.manage("collecte", "retablir")
            self.assertEqual(gh.call_count, 3)
            self.assertEqual(gh.call_args.args[0], "repos/lbuisson/Github-Stats-Bubu/issues/1")
            self.assertIn("state=closed", gh.call_args.args)

    def test_pas_de_cloture_ni_doublon(self):
        issue = dict(user={"login": "github-actions[bot]"}, body="<!-- supervision-bubu:collecte:v1 -->", number=1)
        with patch("incidents.gh", return_value=json.dumps([[issue]])) as gh, \
             patch("incidents.recovered", return_value=False):
            incidents.manage("collecte", "retablir")
            incidents.manage("collecte", "ouvrir")
            self.assertEqual(gh.call_count, 2)
