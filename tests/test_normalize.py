# -*- coding: utf-8 -*-
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import normalize as N

MINI = json.loads((ROOT / "tests/fixtures/mini_breeds.json").read_text(encoding="utf-8"))
CORE = json.loads((ROOT / "tests/normalize_core_cases.json").read_text(encoding="utf-8"))


class Canon(unittest.TestCase):
    def test_canon(self):
        self.assertEqual(N.canon("  Йоркширский   ТЕРЬЕР "), "йоркширский терьер")
        self.assertEqual(N.canon("Ёж «ушастый»"), "еж ушастый")
        self.assertEqual(N.canon("Мейн-кун"), "мейн кун")
        self.assertEqual(N.canon("Чихуахуa"), "чихуахуа")          # латинская a внутри кириллического слова
        self.assertEqual(N.canon("Labrador"), "labrador")           # латинское слово не трогаем
        self.assertEqual(N.canon(None), "")
        self.assertEqual(N.canon("б/п"), "б п")


class Core(unittest.TestCase):
    def test_cases(self):
        bad = []
        for c in CORE:
            r = N.normalize(c["text"], c["species"], MINI)
            got = (r["id"], r["how"]) if r else (None, None)
            want = (c["id"], c["how"] if c["id"] else None)
            if got[0] != want[0] or (c["how"] and got[1] != want[1]):
                bad.append((c["text"], c["species"], want, got))
        self.assertEqual(bad, [])

    def test_index_is_not_shared_between_datasets(self):
        # индекс помнит сам набор, а не его адрес в памяти: адрес удалённого словаря достаётся следующему
        one = lambda n: {"breeds": [{"id": "x-%d" % n, "kind": "breed", "species": "dog", "name_ru": "Такса", "name_en": None}]}  # noqa: E731
        self.assertEqual([n for n in range(200) if N.normalize("такса", "dog", one(n))["id"] != "x-%d" % n], [])

    def test_result_shape(self):
        r = N.normalize("йорк", "dog", MINI)
        self.assertEqual(r, {"id": "dog-yorkshire-terrier", "kind": "breed", "how": "alias"})


@unittest.skipUnless((ROOT / "data" / "breeds.json").exists() and (ROOT / "tests" / "normalize_cases.json").exists(), "data/breeds.json ещё не собран")
class Real(unittest.TestCase):
    def test_cases_on_real_data(self):
        cases = json.loads((ROOT / "tests" / "normalize_cases.json").read_text(encoding="utf-8"))
        bad = []
        for c in cases:
            r = N.normalize(c["text"], c["species"])
            if (r["id"] if r else None) != c["id"]:
                bad.append((c["text"], c["species"], c["id"], r))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
