# -*- coding: utf-8 -*-
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_wikidata as W

def fx(name): return json.loads((ROOT / "tests/fixtures" / name).read_text(encoding="utf-8"))["results"]["bindings"]


class Parse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dogs = {x["label_en"]: x for x in W.parse_sparql(fx("wd_dog_sample.json"), "dog")}
        cls.cats = {x["label_en"]: x for x in W.parse_sparql(fx("wd_cat_sample.json"), "cat")}

    def test_basic_fields(self):
        b = self.dogs["German Spitz"]
        self.assertEqual((b["qid"], b["species"], b["label_ru"], b["ruwiki_title"], b["country"], b["akc_id"]),
                         ("Q38655", "dog", "Немецкий шпиц", "Немецкий шпиц", "DE", "german-spitz"))
        self.assertEqual(b["aliases_ru"], ["Волчий шпиц"])
        self.assertEqual(b["aliases_en"], [])

    def test_rows_with_two_countries_merge_into_one_item(self):
        b = self.dogs["Labrador Retriever"]
        self.assertEqual((b["countries"], b["country"]), (["CA", "GB"], None))
        self.assertEqual(b["aliases_en"], ["Lab", "Labrador"])
        self.assertEqual(len([x for x in self.dogs.values() if x["qid"] == b["qid"]]), 1)

    def test_ruwiki_title_drops_disambiguation_tail(self):
        b = self.dogs["Kintamani"]
        self.assertEqual((b["ruwiki_title"], b["ruwiki_url"]), ("Кинтамани", "https://ru.wikipedia.org/wiki/Кинтамани_(порода_собак)"))

    def test_non_item_ids_are_skipped(self):
        rows = [{"b": {"value": "http://www.wikidata.org/entity/Q162427-S2"}, "en": {"value": "x"}},
                {"b": {"value": "http://www.wikidata.org/entity/Q5"}, "en": {"value": "y"}}]
        self.assertEqual([i["qid"] for i in W.parse_sparql(rows, "dog")], ["Q5"])

    def test_cat(self):
        b = self.cats["Scottish Fold"]
        self.assertEqual((b["species"], b["label_ru"], b["country"], b["akc_id"]), ("cat", "Шотландская вислоухая кошка", None, None))


@unittest.skipUnless((ROOT / "build" / "wikidata.json").exists(), "build/wikidata.json не выгружен")
class Built(unittest.TestCase):
    def test_built(self):
        items = json.loads((ROOT / "build" / "wikidata.json").read_text(encoding="utf-8"))["items"]
        qids = [x["qid"] for x in items]
        self.assertEqual(len(qids), len(set(qids)))
        self.assertGreaterEqual(sum(x["species"] == "dog" for x in items), 1000)
        self.assertGreaterEqual(sum(x["species"] == "cat" for x in items), 120)
        by = {x["qid"]: x for x in items}
        self.assertEqual(by["Q38655"]["label_en"], "German Spitz")
        self.assertEqual((by["Q39579"]["label_en"], by["Q39579"]["wd_class"]), ("Pomeranian", "variety"))
        self.assertTrue(any(x["label_en"] and x["label_en"].lower() == "maine coon" for x in items if x["species"] == "cat"))


if __name__ == "__main__":
    unittest.main()
