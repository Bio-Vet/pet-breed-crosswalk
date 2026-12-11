# -*- coding: utf-8 -*-
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_fci as F

FX = ROOT / "tests" / "fixtures"
def fx(name): return (FX / name).read_text(encoding="utf-8")


class ParseGroup(unittest.TestCase):
    def test_german_spitz_with_varieties(self):
        b = {x["number"]: x for x in F.parse_group(fx("fci_g5_spitz.html"))}[97]
        self.assertEqual((b["name_en"], b["name_orig"], b["group"], b["section"]), ("GERMAN SPITZ", "DEUTSCHER SPITZ", 5, 4))
        self.assertEqual(b["section_name"], "European Spitz")
        self.assertEqual(b["countries"], ["GERMANY"])
        names = [v["name"] for v in b["varieties"]]
        self.assertEqual(names, ["Keeshond (Wolfspitz)", "Giant spitz", "Medium size Spitz", "Miniature Spitz", "Pomeranian"])
        self.assertIn("white", b["varieties"][1]["sub"])
        self.assertEqual(b["url"], "https://www.fci.be/en/nomenclature/GERMAN-SPITZ-97.html")

    def test_subsection_and_two_countries(self):
        bs = {x["number"]: x for x in F.parse_group(fx("fci_g2_pinscher.html"))}
        self.assertEqual(bs[64]["subsection"], "1.1 Pinscher")
        self.assertEqual((bs[64]["group"], bs[64]["section"]), (2, 1))
        self.assertEqual(bs[356]["countries"], ["DENMARK", "SWEDEN"])
        self.assertEqual(bs[185]["countries"], ["GERMANY"])

    def test_dachshund_no_section(self):
        (b,) = F.parse_group(fx("fci_g4.html"))
        self.assertEqual((b["number"], b["name_en"], b["name_orig"], b["group"], b["section"]), (148, "DACHSHUND", None, 4, None))
        self.assertEqual([v["name"] for v in b["varieties"]], ["Standard", "Miniature", "Rabbit Dachshund"])
        self.assertEqual(b["varieties"][2]["sub"], ["Smooth-haired", "Long-haired", "Wire-haired"])


class Small(unittest.TestCase):
    def test_split_name(self):
        self.assertEqual(F.split_name("SUOMENPYSTYKORVA (49) (FINNISH SPITZ)"), (49, "FINNISH SPITZ", "SUOMENPYSTYKORVA"))
        self.assertEqual(F.split_name("CANADIAN ESKIMO DOG (211)"), (211, "CANADIAN ESKIMO DOG", None))
        self.assertEqual(F.split_name("TATRANSK&#221; DURI&#268;  (377) (TATRA HOUND)"), (377, "TATRA HOUND", "TATRANSKÝ DURIČ"))
        self.assertEqual(F.split_name("RATONERO BODEGUERO ANDALUZ (371) (ANDALUSIAN TERRIER, SHERRY TERRIER)")[1], "ANDALUSIAN TERRIER, SHERRY TERRIER")

    def test_provisional(self):
        self.assertEqual(F.parse_provisional(fx("fci_provisional.html")), {378, 376, 375, 377})

    def test_breed_page(self):
        b = F.parse_breed_page(fx("fci_breed_365.html"), "https://www.fci.be/en/nomenclature/YAKUTIAN-LAIKA-365.html")
        self.assertEqual((b["number"], b["name_en"], b["name_orig"], b["group"], b["section_name"]),
                         (365, "YAKUTIAN LAIKA", "YAKUTSKAYA LAIKA", 5, "Nordic Sledge Dogs"))
        self.assertEqual((b["countries"], b["country"], b["varieties"]), (["RUSSIAN FEDERATION"], "RU", []))

    def test_one_country(self):
        self.assertEqual([F.one_country(c) for c in (["GERMANY"], ["NORTHERN RUSSIA", "SIBERIA"], ["BELGIUM", "FRANCE"], ["MIDDLE EAST"], [])],
                         ["DE", "RU", None, None, None])

    def test_country_iso(self):
        self.assertEqual([F.country_iso(x) for x in ("GERMANY", "GREAT BRITAIN", "THE NETHERLANDS", "RUSSIA", "ATLANTIS")], ["DE", "GB", "NL", "RU", None])


@unittest.skipUnless((ROOT / "build" / "fci.json").exists(), "build/fci.json не выгружен")
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((ROOT / "build" / "fci.json").read_text(encoding="utf-8"))
        cls.by = {b["number"]: b for b in cls.d["breeds"]}

    def test_anchors(self):
        for num, name, group in ((166, "GERMAN SHEPHERD DOG", 1), (86, "YORKSHIRE TERRIER", 3), (97, "GERMAN SPITZ", 5), (148, "DACHSHUND", 4),
                                 (122, "LABRADOR RETRIEVER", 8), (218, "CHIHUAHUA", 9)):
            self.assertEqual((self.by[num]["name_en"], self.by[num]["group"]), (name, group))
        self.assertIn("Pomeranian", [v["name"] for v in self.by[97]["varieties"]])

    def test_complete(self):
        nums = [b["number"] for b in self.d["breeds"]]
        self.assertEqual(len(nums), len(set(nums)))
        self.assertGreaterEqual(len(nums), 340)
        self.assertEqual({b["group"] for b in self.d["breeds"]}, set(range(1, 11)))
        self.assertEqual(self.by[365]["status"], "provisional")
        self.assertEqual(self.by[166]["status"], "definitive")
        self.assertEqual([(b["number"], b["countries"]) for b in self.d["breeds"]
                          if len(b["countries"]) == 1 and not b["country"] and b["countries"][0].upper() not in F.NOT_A_COUNTRY], [])
        self.assertEqual((self.by[365]["section"], self.by[365]["group"]), (1, 5))
        self.assertGreaterEqual(len(nums), 360)


if __name__ == "__main__":
    unittest.main()
