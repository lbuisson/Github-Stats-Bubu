from copy import deepcopy
from datetime import datetime, timezone, timedelta
from xml.etree import ElementTree
from stats import analyse, collect, MODULES, WEB
from dashboard import chart, badge
from test_fixtures import FixtureTestCase, synthetic_row


class Tests(FixtureTestCase):
    def setUp(self):
        super().setUp()
        self.start = synthetic_row()
        self.base = datetime.fromisoformat(self.start['at'])
        self.second = deepcopy(self.start)
        self.second['at'] = (self.base + timedelta(minutes=1)).isoformat()
        self.module = self.second['modules']['dices']
        self.old = self.module['live'][0]
        self.initial = self.old['count']

    def test_remplacement_et_archivage(self):
        self.module['live'] = [dict(self.old, asset=111, count=3)]
        third = deepcopy(self.second)
        third['at'] = (self.base + timedelta(days=1)).isoformat()
        third['modules']['dices'].update(latest="v9.0.0", live=[dict(self.old, asset=222, tag="v9.0.0", count=4)])
        ledger, days, delta, months, recent = analyse([self.start, self.second, third])
        self.assertEqual(len(ledger["dices"]), 3)
        self.assertEqual(days[max(days)]["dices"], self.initial+7)
        self.assertEqual(recent["dices"], 7)
        self.assertEqual(sum(m["dices"] for m in months.values()), 7)
        ElementTree.fromstring(chart(list(MODULES), days[max(days)], days))

    def test_meme_jour(self):
        self.old['count'] += 2
        third = deepcopy(self.second)
        third['at'] = (self.base + timedelta(minutes=2)).isoformat()
        _, days, delta, _, recent = analyse([self.start, self.second, third])
        self.assertEqual(len(days), 1)
        self.assertEqual(recent["dices"], 2)

    def test_fenetre_et_mois(self):
        self.old['count'] += 7
        third = deepcopy(self.second)
        third['at'] = (self.base + timedelta(days=32)).isoformat()
        third['modules']['dices']['live'][0]['count'] += 1
        _, _, _, months, recent = analyse([self.start, self.second, third])
        self.assertEqual(len(months), 2)
        self.assertEqual(recent["dices"], 1)

    def test_baisse_refusee(self):
        self.old['count'] -= 1
        with self.assertRaises(ValueError):
            analyse([self.start, self.second])

    def test_filtre(self):
        _, repo, prefix, _ = MODULES["dices"]
        name = prefix + "-1.0.0.zip"
        asset = dict(state="uploaded", id=11, name=name, download_count=5,
                     browser_download_url=WEB+repo+"/releases/download/v1.0.0/"+name)
        release = dict(id=45, tag_name="v1.0.0", draft=False, prerelease=False,
                       assets=[asset, dict(asset, name="module.json", download_count=73),
                               dict(asset, name="sources.zip"), dict(asset, name="SHA256SUMS.txt")])
        data = {repo: dict(full_name="lbuisson/"+repo, private=False, stargazers_count=1),
                repo+"/releases/latest": release,
                repo+"/releases?per_page=100&page=1": [release, dict(release, prerelease=True)]}
        self.assertEqual([x["count"] for x in collect("dices", data.get)["live"]], [5])
        release["assets"].pop(0)
        with self.assertRaises(ValueError):
            collect("dices", data.get)

    def test_graphique(self):
        ElementTree.fromstring(badge("ZIP cumulés", 45, "#abcdef"))
        _, days, *_ = analyse([self.start])
        ElementTree.fromstring(chart(list(MODULES), days[max(days)], days))

    def test_protection_nettoyage(self):
        from nettoyage import target
        current = dict(self.old, tag="v9.0.0", release=999, asset=111)
        active = dict(latest="v9.0.0", live=[current, self.old])
        saved = deepcopy(active)
        self.assertEqual(target(saved, active, self.old["tag"]), self.old)
        with self.assertRaises(ValueError):
            target(saved, active, current["tag"])
        self.old["count"] += 1
        with self.assertRaises(ValueError):
            target(saved, active, self.old["tag"])
