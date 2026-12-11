# -*- coding: utf-8 -*-
import json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from normalize import canon, normalize

ALIASES = ROOT / "curated" / "aliases.json"
DATA = ROOT / "data" / "breeds.json"
CAND = ROOT / "cache" / "alias_candidates.json"


@unittest.skipUnless(DATA.exists(), "data/breeds.json не собран")
class Aliases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.aliases = json.loads(ALIASES.read_text(encoding="utf-8"))
        cls.by = {b["id"]: b for b in json.loads(DATA.read_text(encoding="utf-8"))["breeds"]}

    def test_shape_and_source(self):
        self.assertGreaterEqual(len(self.aliases), 150)
        for a in self.aliases:
            self.assertEqual(set(a), {"id", "alias", "lang", "source"}, a)
            self.assertIn(a["id"], self.by, a)
            self.assertIn(a["lang"], ("ru", "en"), a)
            self.assertTrue(a["source"] in ("wikidata", "bio.vet search log") or a["source"].startswith("https://"), a)

    @unittest.skipUnless(CAND.exists(), "нет cache/alias_candidates.json (внутренний файл)")
    def test_every_alias_has_a_public_source(self):
        # написание с источником «wikidata» / «поиск сайта» должно там действительно встречаться
        c = json.loads(CAND.read_text(encoding="utf-8"))
        search = {canon(x["q"]) for x in c.get("search", [])}
        for a in self.aliases:
            if a["source"] == "bio.vet search log":
                self.assertIn(canon(a["alias"]), search, a)
            elif a["source"] == "wikidata":
                seen = {canon(x["alias"]) for x in c.get("public", {}).get(a["id"], []) if x["source"] == "wikidata"}
                self.assertIn(canon(a["alias"]), seen, a)

    def test_known_spellings(self):
        self.assertEqual(normalize("йорк", "dog")["id"], "dog-yorkshire-terrier")
        self.assertEqual(normalize("шпиц", "dog")["id"], "dog-group-spitz")
        self.assertEqual(normalize("шотландская", "cat")["id"], "cat-group-scottish")
        self.assertEqual(normalize("скоттиш-фолд", "cat")["id"], "cat-scottish-fold")
        self.assertEqual(normalize("британская вислоухая", "cat")["id"], "cat-scottish-fold")   # такой породы нет: вислоухие — шотландские
        self.assertEqual(normalize("DSH", "dog"), None)

    def test_validator_passes(self):
        r = subprocess.run(["node", str(ROOT / "scripts" / "validate.mjs"), str(DATA)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()
