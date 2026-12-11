# -*- coding: utf-8 -*-
import json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build as B

HAVE = all((ROOT / "build" / f).exists() for f in ("fci.json", "rkf.json", "wikidata.json", "cats.json"))


class Small(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(B.slug("German Spitz"), "german-spitz")
        self.assertEqual(B.slug("Grønlandshund / Fox Terrier (Wire)"), "gronlandshund-fox-terrier-wire")
        self.assertEqual(B.slug("  Cão de Gado  "), "cao-de-gado")
        self.assertEqual(B.slug("Aphrodite's Giant"), "aphrodites-giant")
        self.assertEqual(B.slug("French White & Black Hound"), "french-white-and-black-hound")
        self.assertEqual(B.slug("Cirneco dell'Etna"), "cirneco-dell-etna")

    def test_title(self):
        self.assertEqual(B.title("GERMAN SPITZ"), "German Spitz")
        self.assertEqual(B.title("IRISH GLEN OF IMAAL TERRIER"), "Irish Glen of Imaal Terrier")
        self.assertEqual(B.title("FOX TERRIER (WIRE)"), "Fox Terrier (Wire)")
        self.assertEqual(B.title("WIRE-HAIRED POINTING GRIFFON KORTHALS"), "Wire-Haired Pointing Griffon Korthals")
        self.assertEqual(B.title("ST. BERNARD"), "St. Bernard")
        # артикль перед апострофом — строчный, слово после него — с прописной
        self.assertEqual(B.title("BRAQUE DE L'ARIÈGE"), "Braque de l'Ariège")
        self.assertEqual(B.title("CHIEN D'ARTOIS"), "Chien d'Artois")
        self.assertEqual(B.title("SEGUGIO DELL'APPENNINO"), "Segugio dell'Appennino")
        self.assertEqual(B.title("HYGEN'S HOUND"), "Hygen's Hound")
        # разрыв после дефиса — вёрстка FCI, а не часть названия; тире между двумя названиями остаётся
        self.assertEqual(B.title("GERMAN SHORT- HAIRED POINTING DOG"), "German Short-Haired Pointing Dog")
        self.assertEqual(B.title("BORZOI - RUSSIAN HUNTING SIGHTHOUND"), "Borzoi - Russian Hunting Sighthound")

    def test_variety_name(self):
        self.assertEqual(B.variety_name("Dachshund", "Rabbit Dachshund"), ("Rabbit Dachshund", []))
        self.assertEqual(B.variety_name("Dachshund", "Standard"), ("Dachshund (Standard)", []))
        self.assertEqual(B.variety_name("German Spitz", "Keeshond (Wolfspitz)"), ("Keeshond", ["Wolfspitz"]))
        self.assertEqual(B.variety_name("Poodle", "Toy"), ("Poodle (Toy)", []))

    def test_cat_name(self):
        self.assertEqual(B.cat_name("Highland Fold (Scottish Fold Longhair)"), ("Highland Fold", ["Scottish Fold Longhair"]))
        self.assertEqual(B.cat_name("Persian / Colourpoint Himalayan"), ("Persian", ["Colourpoint Himalayan"]))
        self.assertEqual(B.cat_name("Maine Coon"), ("Maine Coon", []))

    def test_id_stability(self):
        old = [{"id": "dog-a"}, {"id": "dog-b"}]
        self.assertEqual(B.lost_ids(old, [{"id": "dog-a"}, {"id": "dog-b", "deprecated": True}]), [])
        self.assertEqual(B.lost_ids(old, [{"id": "dog-a"}]), ["dog-b"])


@unittest.skipUnless(HAVE, "build/*.json не выгружены")
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.report = B.build()
        cls.by = {b["id"]: b for b in cls.doc["breeds"]}

    def test_every_fci_breed_exactly_once(self):
        fci = json.loads((ROOT / "build" / "fci.json").read_text(encoding="utf-8"))["breeds"]
        nums = sorted(b["fci"]["number"] for b in self.doc["breeds"] if b["fci"] and b["kind"] == "breed")
        self.assertEqual(nums, sorted(x["number"] for x in fci))

    def test_german_spitz_and_varieties(self):
        b = self.by["dog-german-spitz"]
        self.assertEqual((b["fci"]["number"], b["fci"]["group"], b["name_ru"], b["country"], b["kind"]), (97, 5, "Немецкий шпиц", "DE", "breed"))
        self.assertEqual(b["rkf"], {"listed": True, "national": False})
        p = self.by["dog-german-spitz-pomeranian"]
        self.assertEqual((p["kind"], p["parent"], p["name_en"]), ("variety", "dog-german-spitz", "Pomeranian"))
        k = self.by["dog-german-spitz-miniature-spitz"]
        self.assertEqual((k["kind"], k["parent"]), ("variety", "dog-german-spitz"))
        self.assertNotEqual(k["id"], p["id"])

    def test_dachshund(self):
        self.assertEqual(self.by["dog-dachshund"]["fci"]["number"], 148)
        self.assertEqual(self.by["dog-dachshund-rabbit-dachshund"]["parent"], "dog-dachshund")
        self.assertEqual(self.by["dog-dachshund-standard"]["name_en"], "Dachshund (Standard)")

    def test_provisional_and_national(self):
        self.assertEqual(self.by["dog-yakutian-laika"]["fci"]["status"], "provisional")
        nat = [b for b in self.doc["breeds"] if b["rkf"] and b["rkf"]["national"]]
        self.assertGreaterEqual(len(nat), 25)
        self.assertTrue(all(b["fci"] is None and b["name_ru"] for b in nat))

    def test_cats(self):
        m = self.by["cat-maine-coon"]
        self.assertTrue(m["wikidata"] and m["wikidata"].startswith("Q"))
        self.assertEqual(m["cat_registries"], {"wcf": True, "fife": True, "tica": True, "cfa": True})
        self.assertTrue(m["name_ru"])
        self.assertIn("cat_registries", m["sources"])
        # одно название в двух категориях WCF (ABL и ABS) — две записи с уточнением шерсти
        self.assertEqual(self.by["cat-american-bobtail-longhair"]["name_en"], "American Bobtail Longhair")
        self.assertEqual(self.by["cat-american-bobtail-shorthair"]["name_en"], "American Bobtail Shorthair")

    def test_registry_silence_is_not_false(self):
        reg = lambda i: self.by[i]["cat_registries"]  # noqa: E731
        # CFA — по её собственному списку пород, а не по чужой таблице WCF
        for i in ("cat-havana", "cat-laperm", "cat-laperm-longhair", "cat-toy-bob", "cat-cymric", "cat-burmilla-longhair",
                  "cat-japanese-bobtail-longhair", "cat-bengal-longhair", "cat-scottish-straight", "cat-highland-straight"):
            self.assertIs(reg(i)["cfa"], True, i)
            self.assertIn("https://cfa.org/breed/", self.by[i]["sources"]["cat_registries"], i)
        self.assertIs(reg("cat-kurilian-bobtail")["cfa"], False)
        # TICA закрыта для выгрузки: нет в таблице WCF — неизвестно, а не «не признаёт»
        self.assertIsNone(reg("cat-toy-bob")["tica"])
        self.assertFalse([b["id"] for b in self.doc["breeds"] if (b["cat_registries"] or {}).get("tica") is False])
        # таблица WCF и список стандартов WCF противоречат друг другу
        self.assertIsNone(reg("cat-egyptian-mau")["wcf"])
        self.assertIs(reg("cat-sokoke")["wcf"], False)

    def test_country(self):
        c = lambda i: (self.by[i]["country"], self.by[i]["sources"].get("country", ""))  # noqa: E731
        self.assertEqual(c("dog-hotosho")[0], "RU")  # порода РКФ — страна со страницы РКФ
        self.assertTrue(c("dog-hotosho")[1].startswith("https://info.rkf.online/article/"))
        self.assertEqual((c("dog-moscow-watchdog")[0], c("dog-russian-spaniel")[0], c("cat-neva-masquerade")[0]), ("RU", "RU", "RU"))
        self.assertEqual(c("dog-karakachan-dog")[0], "BG")
        for i in ("cat-himalayan", "cat-turkish-van", "dog-american-eskimo-dog"):  # источники расходятся
            self.assertEqual(c(i), (None, ""), i)
        # у пород FCI страна только от FCI: две страны или регион → пусто, Wikidata этого не перебивает
        self.assertEqual(c("dog-bouvier-des-flandres"), (None, ""))
        self.assertFalse([b["id"] for b in self.doc["breeds"] if b["fci"] and "wikidata" in b["sources"].get("country", "")])
        self.assertNotIn("SU", {b["country"] for b in self.doc["breeds"]})
        for i in ("cat-balinese", "cat-nebelung", "cat-sokoke", "dog-basque-shepherd-dog"):  # в Википедии стран несколько
            self.assertEqual(c(i), (None, ""), i)
        self.assertFalse([b["id"] for b in self.doc["breeds"] if b["kind"] == "group" and b["country"]])

    def test_health_ref_tail_and_decisions(self):
        h = lambda i: self.by[i]["health_ref"]  # noqa: E731
        self.assertEqual(h("reptile-bearded-dragon"), "borodataya-agama")  # «Бородатая агама: содержание, уход и здоровье»
        self.assertEqual(h("bird-amazon-parrot"), "amazon")                # «Амазон (попугай): содержание…»
        self.assertEqual(h("dog-akita"), "akita-inu")
        self.assertEqual((h("dog-welsh-corgi-pembroke"), h("dog-group-welsh-corgi")), ("velsh-korgi", "velsh-korgi"))
        self.assertEqual(h("rabbit-rabbit"), "dekorativnyy-krolik")
        self.assertIsNone(h("reptile-turtle"))  # под записью два разных справочника — ни одного

    def test_groups_and_species_after_review(self):
        self.assertEqual(len(self.by["dog-group-swiss-mountain-dog"]["members"]), 4)
        self.assertIn("cat-japanese-bobtail-longhair", self.by["cat-group-bobtail"]["members"])
        self.assertIn("small_pet-djungarian-hamster", self.by)
        self.assertNotIn("small_pet-dwarf-hamster", self.by)
        self.assertNotIn("Suffolk", self.by["cat-havana"]["aliases_en"])
        self.assertNotIn("агама", self.by["reptile-bearded-dragon"]["aliases_ru"])
        self.assertEqual(self.by["cat-asian"]["name_ru"], "Азиатская кошка")
        self.assertEqual(self.by["dog-poodle-miniature"]["name_ru"], "Миниатюрный пудель")

    def test_health_ref(self):
        self.assertEqual(self.by["dog-german-shepherd-dog"]["health_ref"], "nemetskaya-ovcharka")
        self.assertGreaterEqual(sum(1 for b in self.doc["breeds"] if b["health_ref"]), 80)

    def test_no_health_fields_and_sources(self):
        for b in self.doc["breeds"]:
            self.assertFalse({"lifespan", "weight", "predispositions"} & set(b), b["id"])
            if b["fci"]:
                self.assertTrue(b["sources"]["fci"].startswith("https://www.fci.be/"), b["id"])
            if b["name_orig"]:
                self.assertTrue(b["sources"].get("name_orig"), b["id"])

    def test_deterministic(self):
        again, _ = B.build()
        self.assertEqual(json.dumps(again, ensure_ascii=False, sort_keys=True), json.dumps(self.doc, ensure_ascii=False, sort_keys=True))

    def test_every_breed_has_russian_name(self):
        self.assertEqual([i for i, b in self.by.items() if not b["name_ru"]], [])
        self.assertEqual(self.by["dog-swiss-hound-schwyz-hound"]["name_ru"], "Швицкая гончая")
        own = [i for i, b in self.by.items() if b["species"] in ("dog", "cat") and b["kind"] in ("breed", "variety")
               and not b["sources"]["name_ru"].startswith("http")]
        self.assertEqual(len(own), 21)  # перевод БиоВет, а не название из реестра: помечен в источнике
        self.assertTrue(all("translated by BioVet" in self.by[i]["sources"]["name_ru"] for i in own))

    def test_rkf_typos_fixed(self):
        self.assertEqual([self.by[i]["name_ru"] for i in ("dog-hygen-hound", "dog-little-lion-dog")], ["Хигенская гончая", "Малая львиная собака"])

    def test_alias_never_repeats_the_name(self):
        rep = [i for i, b in self.by.items() if b["name_ru"] and B.canon(b["name_ru"]) in {B.canon(a) for a in b["aliases_ru"]}]
        self.assertEqual(rep, [])
        self.assertEqual([a for b in self.by.values() for a in b["aliases_ru"] if "короткошёрст" in a and "длинношёрст" in a], [])

    def test_name_ru_decision_overrides(self):
        doc, _ = B.build(extra_decisions=[{"type": "name-ru", "id": "dog-german-spitz", "name_ru": "Шпиц немецкий", "source": "https://example.org/x"}])
        b = {r["id"]: r for r in doc["breeds"]}["dog-german-spitz"]
        self.assertEqual((b["name_ru"], b["sources"]["name_ru"]), ("Шпиц немецкий", "https://example.org/x"))

    def test_wd_extra_same_attaches_qid_to_record_without_one(self):
        free = next(b for b in self.doc["breeds"] if b["species"] == "dog" and b["kind"] == "variety" and not b["wikidata"])
        used = {b["wikidata"] for b in self.doc["breeds"]}
        wd = json.loads((ROOT / "build" / "wikidata.json").read_text(encoding="utf-8"))["items"]
        q = next(w["qid"] for w in wd if w["species"] == "dog" and w["qid"] not in used)
        doc, _ = B.build(extra_decisions=[{"type": "wd-extra", "wikidata": q, "decision": "same", "same_as": free["id"]}])
        b = {r["id"]: r for r in doc["breeds"]}[free["id"]]
        self.assertEqual((b["wikidata"], b["sources"]["wikidata"]), (q, "https://www.wikidata.org/wiki/" + q))
        self.assertEqual(len(doc["breeds"]), len(self.doc["breeds"]))

    def test_wd_extra_same_replaces_auto_attached_qid(self):
        # QID, подобранный по названию автоматически, уступает проверенному решению «same»
        decided = {d.get("wikidata") for d in json.loads((ROOT / "curated" / "match_decisions.json").read_text(encoding="utf-8"))}
        target = next(b for b in self.doc["breeds"] if b["species"] == "dog" and b["fci"] and b["wikidata"] and b["wikidata"] not in decided)
        used = {b["wikidata"] for b in self.doc["breeds"]}
        wd = json.loads((ROOT / "build" / "wikidata.json").read_text(encoding="utf-8"))["items"]
        q = next(w["qid"] for w in wd if w["species"] == "dog" and w["qid"] not in used)
        doc, _ = B.build(extra_decisions=[{"type": "wd-extra", "wikidata": q, "decision": "same", "same_as": target["id"]}])
        by = {r["id"]: r for r in doc["breeds"]}
        self.assertEqual((by[target["id"]]["wikidata"], by[target["id"]]["sources"]["wikidata"]), (q, "https://www.wikidata.org/wiki/" + q))
        self.assertNotIn(target["wikidata"], {r["wikidata"] for r in doc["breeds"]})
        self.assertEqual(len(doc["breeds"]), len(self.doc["breeds"]))

    def test_decision_beats_auto_match_without_conflict(self):
        # FCI 77 по решению получает Q38115, на который по названию претендовала разновидность «папийон»
        doc, rep = B.build(extra_decisions=[{"type": "fci-wd", "fci": 77, "wikidata": "Q38115"}])
        by = {r["id"]: r for r in doc["breeds"]}
        self.assertEqual(by["dog-continental-toy-spaniel"]["wikidata"], "Q38115")
        self.assertEqual([r["id"] for r in doc["breeds"] if r["wikidata"] == "Q38115"], ["dog-continental-toy-spaniel"])
        self.assertFalse([t for t in rep["todo"] if t["type"] == "conflict" and t["wikidata"] == "Q38115"])

    def test_rkf_qualifier_in_parentheses_is_part_of_the_name(self):
        # у РКФ «Фокстерьер (гладкошерстный)»: скобка — уточнение, а не второе название породы
        f = self.by["dog-fox-terrier-smooth"]
        self.assertEqual(f["name_ru"], "Фокстерьер (гладкошерстный)")
        self.assertNotIn("гладкошерстный", f["aliases_ru"])
        self.assertEqual(self.by["dog-english-toy-terrier-black-and-tan"]["name_ru"], "Английский той терьер (черно-подпалый)")
        self.assertIn("аиди", self.by["dog-atlas-mountain-dog-aidi"]["aliases_ru"])
        g = self.by["dog-group-fox-terrier"]
        self.assertEqual(sorted(g["members"]), ["dog-fox-terrier-smooth", "dog-fox-terrier-wire"])

    def test_rkf_abbreviation_kept_as_alias(self):
        b = next(b for b in self.doc["breeds"] if b["fci"] and b["fci"]["number"] == 239)
        self.assertEqual(b["name_ru"], "Венгерская выжла жесткошёрстная")
        self.assertIn("Венгерская выжла ж-ш", b["aliases_ru"])

    def test_validator_passes(self):
        tmp = ROOT / "build" / "_test_breeds.json"
        tmp.write_text(json.dumps(self.doc, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["node", str(ROOT / "scripts" / "validate.mjs"), str(tmp)], capture_output=True, text=True)
        tmp.unlink()
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()
