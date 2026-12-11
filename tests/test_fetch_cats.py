# -*- coding: utf-8 -*-
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_cats as C

def fx(name): return (ROOT / "tests/fixtures" / name).read_text(encoding="utf-8")


class Cfa(unittest.TestCase):
    def test_sitemap(self):
        x = "<url><loc>https://cfa.org/breed/havana-brown/</loc></url><url><loc>https://cfa.org/breeds/</loc></url>"
        self.assertEqual(C.parse_cfa(x), {"havana-brown": "https://cfa.org/breed/havana-brown/"})


class WcfEms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = C.parse_wcf_ems(fx("wcf_ems_sample.txt"))
        cls.by = {r["ems"]: r for r in cls.rows}

    def test_row(self):
        r = self.by["BLH"]
        self.assertEqual((r["name_en"], r["category"]), ("British Longhair", "LONGHAIR"))
        self.assertEqual(r["registries"], {"wcf": True, "fife": True, "tica": True, "cfa": False})
        self.assertEqual(r["recognized_by"], ["WCF", "FIFE", "TICA", "GCCF", "SACC", "LOOF"])

    def test_all_means_four_registries(self):
        self.assertEqual(self.by["PER"]["registries"], {"wcf": True, "fife": True, "tica": True, "cfa": True})
        self.assertEqual(self.by["PER"]["name_en"], "Persian / Colourpoint Himalayan")

    def test_long_dashes_and_trailing_dash(self):
        self.assertEqual(self.by["SSL"]["recognized_by"], ["WCF", "TICA", "LOOF", "ACF", "CCCA", "NZCF"])

    def test_not_recognized_by_wcf(self):
        self.assertEqual(self.by["CHL"]["registries"], {"wcf": False, "fife": False, "tica": False, "cfa": False})

    def test_irregular_recognition_line(self):
        rows = C.parse_wcf_ems("CATEGORY 3 -  SHORTHAIR\nRussian Blue\nRUS\nblue: ALL / white & black: only WCF - ACF–CCCA–GCCF–NZCF\nSavannah\nSAV\nWCF - TICA\n")
        self.assertEqual([r["ems"] for r in rows], ["RUS", "SAV"])
        self.assertEqual(rows[0]["registries"], {"wcf": True, "fife": True, "tica": True, "cfa": True})
        self.assertEqual(rows[0]["recognized_raw"], "blue: ALL / white & black: only WCF - ACF–CCCA–GCCF–NZCF")
        self.assertEqual(rows[1]["registries"], {"wcf": True, "fife": False, "tica": True, "cfa": False})

    def test_category_switch_and_no_header_rows(self):
        self.assertEqual(self.by["ABL"]["category"], "SEMILONGHAIR")
        self.assertFalse(any("CATEGORY" in r["name_en"] or r["name_en"] == "BREED NAME" for r in self.rows))


class Fife(unittest.TestCase):
    def test_codes(self):
        d = C.parse_fife(fx("fife_breeds_sample.html"))
        self.assertEqual(d["PER"], "Persian")
        self.assertEqual(d["ACS"], "American Curl Shorthair")
        self.assertNotIn("Charcoal", " ".join(d.values()))
        self.assertTrue(all(len(k) == 3 and k.isupper() for k in d))


@unittest.skipUnless((ROOT / "build" / "cats.json").exists(), "build/cats.json не выгружен")
class Built(unittest.TestCase):
    def test_built(self):
        d = json.loads((ROOT / "build" / "cats.json").read_text(encoding="utf-8"))
        wcf = {b["ems"]: b for b in d["wcf"]}
        self.assertEqual(len(wcf), len(d["wcf"]))
        self.assertGreaterEqual(len(wcf), 100)
        self.assertEqual(wcf["MCO"]["registries"], {"wcf": True, "fife": True, "tica": True, "cfa": True})
        self.assertTrue(wcf["RUS"]["registries"]["cfa"])
        self.assertEqual([b["ems"] for b in d["wcf"] if not b["recognized_by"]], [])
        self.assertEqual(d["fife"]["MCO"], "Maine Coon")
        self.assertGreaterEqual(len(d["fife"]), 45)
        self.assertNotIn("HCL", d["fife"])


if __name__ == "__main__":
    unittest.main()
