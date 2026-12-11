# -*- coding: utf-8 -*-
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_rkf as R


class Parse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = R.parse_rkf((ROOT / "tests/fixtures/rkf_standards_g1.html").read_text(encoding="utf-8"))
        cls.by = {x["name_ru"]: x for x in cls.items}

    def test_fci_breed(self):
        b = self.by["Вельш корги пемброк"]
        self.assertEqual((b["fci_number"], b["national"], b["group"]), (39, False, 1))
        self.assertTrue(b["url"].startswith("https://info.rkf.online/article/"))

    def test_national_breed(self):
        b = self.by["Восточноевропейская овчарка"]
        self.assertEqual((b["fci_number"], b["national"], b["group"]), (None, True, 1))

    def test_origin(self):
        o = lambda x: R.parse_origin("<p><strong>%s</strong></p><p>ПРЕДНАЗНАЧЕНИЕ: охота</p>" % x)  # noqa: E731
        self.assertEqual(o("ПРОИСХОЖДЕНИЕ : США<em>.</em>"), "US")
        self.assertEqual(o("ПРОИСХОЖДЕНИЕ: Испания."), "ES")
        self.assertEqual(o("Страна происхождения : Россия."), "RU")
        self.assertEqual(o("ПРОИСХОЖДЕНИЕ : СССР, Россия."), "RU")
        self.assertIsNone(o("ПРОИСХОЖДЕНИЕ : Средняя Азия."))
        self.assertIsNone(o("Выставки и другие мероприятия"))

    def test_provisional_note_is_not_part_of_name(self):
        b = self.by["Австралийская короткохвостая пастушья собака"]
        self.assertEqual((b["fci_number"], b["national"]), (351, False))

    def test_second_group_header_switches_group(self):
        self.assertEqual({x["group"] for x in self.items}, {1, 2})


class Line(unittest.TestCase):
    def test_split(self):
        self.assertEqual(R.split_line("Тыва ыт (Тувинская собака) (Порода признана РКФ на предварительной основе)"),
                         {"name_ru": "Тыва ыт", "alt_ru": ["Тувинская собака"], "fci_number": None, "national": True, "rkf_provisional": True})
        self.assertEqual(R.split_line("Американский булли ( Порода признана РКФ)")["name_ru"], "Американский булли")
        self.assertEqual(R.split_line("Южноафриканский бурбуль  (Порода признана РКФ)")["name_ru"], "Южноафриканский бурбуль")
        self.assertEqual(R.split_line("Немецкий шпиц №97"), {"name_ru": "Немецкий шпиц", "alt_ru": [], "fci_number": 97, "national": False, "rkf_provisional": False})

    def test_roman(self):
        self.assertEqual([R.group_no(x) for x in ("I     группа FCI — Пастушьи", "VIII группа FCI — Ретриверы", "IX   группа FCI", "X    группа FCI — Борзые", "Стандарты пород")],
                         [1, 8, 9, 10, None])


@unittest.skipUnless((ROOT / "build" / "rkf.json").exists(), "build/rkf.json не выгружен")
class Built(unittest.TestCase):
    def test_built(self):
        d = json.loads((ROOT / "build" / "rkf.json").read_text(encoding="utf-8"))["breeds"]
        by = {b["fci_number"]: b for b in d if b["fci_number"]}
        self.assertEqual(by[97]["name_ru"], "Немецкий шпиц")
        self.assertGreaterEqual(len(by), 340)
        nat = [b for b in d if b["national"]]
        self.assertGreaterEqual(len(nat), 25)
        self.assertTrue(all(b["fci_number"] is None for b in nat))
        self.assertIn("Русский охотничий спаниель", {b["name_ru"] for b in nat})
        self.assertTrue(all(1 <= b["group"] <= 10 for b in d))


if __name__ == "__main__":
    unittest.main()
