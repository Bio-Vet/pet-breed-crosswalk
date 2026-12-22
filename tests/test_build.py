# -*- coding: utf-8 -*-
import json, pathlib, re, subprocess, sys, unittest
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

    def test_status_of(self):
        r = B._rec
        self.assertEqual(B.status_of(r(id="dog-a", species="dog", fci={"number": 1, "group": 1, "section": 1, "status": "provisional"})), "recognized")
        self.assertEqual(B.status_of(r(id="dog-a", species="dog", rkf={"listed": True, "national": True})), "recognized")
        self.assertEqual(B.status_of(r(id="cat-a", species="cat", cat_registries={"wcf": False, "fife": None, "tica": True, "cfa": False})), "recognized")
        self.assertEqual(B.status_of(r(id="dog-a", species="dog", clubs={"AKC": "https://akc.org/x"})), "recognized")
        self.assertEqual(B.status_of(r(id="dog-a", kind="designer", species="dog")), "unrecognized")
        for k in ("group", "species", "mix", "unknown"):
            self.assertIsNone(B.status_of(r(id="dog-a", kind=k, species="dog")))
        # заданный явно статус (вымершая, экспериментальная) не перебивается
        self.assertEqual(B.status_of(r(id="dog-a", species="dog", status="extinct")), "extinct")
        # разновидность без своих признаков (FCI, клубы) статуса не получает
        self.assertIsNone(B.status_of(r(id="dog-a-b", kind="variety", parent="dog-a", species="dog")))

    def test_apply_additions(self):
        recs = [B._rec(id="dog-a", species="dog", name_en="A"), B._rec(id="small_pet-rat", kind="species", species="small_pet", name_en="Rat")]
        add = {"records": [{"id": "dog-b", "species": "dog", "name_en": "B", "status": "unrecognized", "clubs": {"UKC": "https://ukc/b"},
                            "sources": {"name_en": "https://ukc/b"}, "aliases_en": [{"alias": "Bee", "source": "https://ukc/b"}]}],
               "updates": [{"id": "dog-a", "clubs": {"AKC": "https://akc/a"}, "aliases_en": [{"alias": "Ay", "source": "https://akc/a"}]},
                           {"id": "small_pet-rat", "wikidata": "Q184224", "latin": "Rattus norvegicus", "sources": {"wikidata": "https://en.wikipedia.org/wiki/Brown_rat"}},
                           {"id": "dog-zzz", "clubs": {"KC": "https://kc/z"}}]}
        todo = []
        out = B.apply_additions(recs, add, todo)
        by = {r["id"]: r for r in out}
        self.assertEqual(by["dog-b"]["clubs"], {"UKC": "https://ukc/b"})
        self.assertEqual(by["dog-b"]["status"], "unrecognized")
        self.assertEqual(by["dog-b"]["aliases_en"], ["Bee"])  # источник написания живёт в additions.json, в данных — строка
        self.assertEqual(by["dog-a"]["clubs"], {"AKC": "https://akc/a"})
        self.assertIn("Ay", by["dog-a"]["aliases_en"])
        self.assertEqual(by["small_pet-rat"]["wikidata"], "Q184224")
        self.assertEqual(by["small_pet-rat"]["latin"], "Rattus norvegicus")
        self.assertEqual(by["small_pet-rat"]["sources"]["wikidata"], "https://en.wikipedia.org/wiki/Brown_rat")
        self.assertEqual([t["type"] for t in todo], ["update-unknown-id"])
        # написание переезжает от общей записи к конкретной: «снегирь» был у «Дикой птицы», теперь у вида
        recs2 = [B._rec(id="bird-wild-bird", kind="species", species="bird", name_ru="Дикая птица", aliases_ru=["снегирь", "грач"])]
        B.apply_additions(recs2, {"updates": [{"id": "bird-wild-bird", "remove_aliases_ru": ["Снегирь"]}]}, [])
        self.assertEqual(recs2[0]["aliases_ru"], ["грач"])
        # запись переезжает в другой вид: старый номер остаётся, помечен deprecated и ведёт на новый
        recs4 = [B._rec(id="other-horse", kind="species", species="other", name_en="Horse"), B._rec(id="horse-horse", kind="species", species="horse", name_en="Horse")]
        B.apply_additions(recs4, {"updates": [{"id": "other-horse", "deprecated": True, "replaced_by": "horse-horse"}]}, [])
        self.assertEqual((recs4[0]["deprecated"], recs4[0]["replaced_by"]), (True, "horse-horse"))
        # родитель задаётся записи, у которой его не было; заданный не перебивается
        recs3 = [B._rec(id="reptile-a", kind="species", species="reptile", name_en="A"),
                 B._rec(id="reptile-b", kind="species", species="reptile", name_en="B", parent="reptile-x")]
        B.apply_additions(recs3, {"updates": [{"id": "reptile-a", "parent": "reptile-c"}, {"id": "reptile-b", "parent": "reptile-c"}]}, [])
        self.assertEqual([r["parent"] for r in recs3], ["reptile-c", "reptile-x"])
        # заданное название не перебивается, кроме явной замены (ошибка: название другого вида) — с новым источником
        recs5 = [B._rec(id="bird-a", kind="species", species="bird", name_en="A", name_ru="Старое"),
                 B._rec(id="bird-b", kind="species", species="bird", name_en="B", name_ru="Своё")]
        recs5[0]["sources"]["name_ru"] = "https://old"
        B.apply_additions(recs5, {"updates": [{"id": "bird-a", "name_ru": "Новое", "replace": ["name_ru"], "sources": {"name_ru": "https://new"}},
                                              {"id": "bird-b", "name_ru": "Чужое"}]}, [])
        self.assertEqual([(r["name_ru"], r["sources"].get("name_ru")) for r in recs5], [("Новое", "https://new"), ("Своё", None)])
        with self.assertRaises(SystemExit):  # новая запись не может занять выданный id
            B.apply_additions(recs, {"records": [{"id": "dog-a", "species": "dog", "name_en": "A2"}]}, [])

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

    def test_cat_clubs_from_wcf_table(self):
        # таблица WCF называет, какие ещё организации ведут породу: LOOF, ACF, GCCF … — это клубы записи
        b = self.by["cat-american-shorthair"]
        self.assertIn("LOOF", b["clubs"])
        self.assertNotIn("WCF", b["clubs"])  # четыре крупных реестра живут в cat_registries
        self.assertNotIn("ALL", b["clubs"])
        self.assertEqual(b["status"], "recognized")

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

    def test_rkf_nomenclature_without_standard_page(self):
        # в номенклатуре РКФ порода есть, а страницы стандарта на её сайте нет — признание по решению
        f, k = self.by["dog-finnish-spitz"], self.by["dog-karelian-laika"]
        self.assertEqual((f["fci"]["number"], f["rkf"]), (49, {"listed": True, "national": False}))
        self.assertEqual((k["fci"], k["rkf"]), (None, {"listed": True, "national": True}))
        self.assertEqual({f["sources"]["rkf"], k["sources"]["rkf"]}, {B.RKF_LIST})
        # все породы FCI есть и у РКФ; national — «признана РКФ, но не FCI», а не «российская»: чунцин — из Китая
        self.assertEqual([i for i, b in self.by.items() if b["fci"] and b["kind"] == "breed" and not b["rkf"]], [])
        self.assertEqual((self.by["dog-chongqing-dog"]["rkf"]["national"], self.by["dog-chongqing-dog"]["country"]), (True, "CN"))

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
        # TICA: по списку пород её правил (Standing Rules, 13.06.2024, п. 701.4, копия в веб-архиве). «Да» — порода в списке в любом
        # статусе: чемпионская, новая (ANB, PNB) или принятая только к регистрации (RE); «нет» — в списке её нет;
        # молчание таблицы WCF по-прежнему «неизвестно»
        for i in """cat-toy-bob cat-toy-bob-longhair cat-highlander cat-highlander-shorthair cat-serengeti cat-aphrodites-giant-longhair
                    cat-aphrodites-giant-shorthair cat-asian cat-asian-longhair cat-bristol cat-california-spangled cat-ceylon cat-chantilly
                    cat-chinese-harlequin cat-copper cat-burmese-european cat-european-shorthair cat-german-rex cat-mandalay cat-minskin
                    cat-ojos-azules cat-ojos-azules-longhair cat-ragamuffin cat-ruffle cat-safari cat-sokoke cat-vienna-woods
                    cat-york-chocolate""".split():
            self.assertIs(reg(i)["tica"], True, i)
            self.assertIn(B.TICA, self.by[i]["sources"]["cat_registries"], i)
        for i in ("cat-elf", "cat-bambino", "cat-dwelf", "cat-american-ringtail", "cat-foldex", "cat-foldex-longhair", "cat-skookum",
                  "cat-skookum-shorthair", "cat-ukrainian-levkoy"):
            self.assertIs(reg(i)["tica"], False, i)
        for b in self.doc["breeds"]:
            if (b["cat_registries"] or {}).get("tica") is False:
                self.assertIn(B.TICA, b["sources"]["cat_registries"], b["id"])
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
        self.assertIsNone(h("reptile-turtle"))  # обобщённая «Черепаха» — ни к одной статье
        self.assertEqual((h("reptile-pond-slider"), h("reptile-central-asian-tortoise")), ("krasnouhaya-cherepaha", "suhoputnaya-cherepaha"))
        self.assertEqual((h("dog-designer-maltipoo"), h("dog-continental-toy-spaniel-phalene"), h("rabbit-satin")), ("maltipu", "papilon", "satinovyy-krolik"))
        self.assertEqual((h("small_pet-guinea-pig"), h("small_pet-guinea-pig-abyssinian")), (None, "morskaya-svinka-abissinskaya"))

    @unittest.skipUnless(B.HEALTH.exists(), "рядом нет breed-health-reference")
    def test_every_health_record_is_linked_or_explained(self):
        # запись справочника здоровья либо привязана, либо в решениях сказано, почему нет (ids: [])
        dec = json.loads((ROOT / "curated" / "match_decisions.json").read_text(encoding="utf-8"))
        no = {d["health"] for d in dec if d["type"] == "health" and not d["ids"]}
        ids = {b["id"] for b in json.loads(B.HEALTH.read_text(encoding="utf-8"))["breeds"]}
        used = {b["health_ref"] for b in self.doc["breeds"] if b["health_ref"]}
        self.assertEqual((ids - used, used - ids), (no, set()))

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
        # с 1.1: у собак, кошек и у всех пород, разновидностей, помесей — обязательно (наш перевод помечен);
        # у видов экзотов русского названия может не быть, если его нет ни на одной странице-источнике
        # исключение — сомнительное чтение (бирманские, лаосские, гуамские названия) и названия, которые совпали бы с другой
        # породой: лучше пусто, чем неверно; но не у пород FCI и РКФ и не больше двадцати
        bare = [i for i, b in self.by.items() if not b["name_ru"] and (b["species"] in ("dog", "cat") or b["kind"] != "species")]
        # с 1.2: породы птиц (голуби, куры) без русского названия остаются, только если их ведёт клуб или о них есть элемент
        # Wikidata — английское название и номер у них надёжны; остальные без названия в набор не входят
        # с 2.0: то же для скота, овец, коз, свиней и лошадей; морфы без русского названия в набор не входят вовсе
        birds = [i for i in bare if self.by[i]["species"] in ("bird", "cattle", "sheep", "goat", "pig", "horse")]
        self.assertEqual([i for i in bare if self.by[i]["kind"] == "variety" and self.by[i]["species"] not in ("dog", "cat")], [])
        self.assertEqual([i for i in birds if not (self.by[i]["clubs"] or self.by[i]["wikidata"])], [])
        bare = [i for i in bare if i not in birds]
        self.assertLessEqual(len(bare), 20, bare)
        self.assertEqual([i for i in bare if self.by[i]["fci"] or self.by[i]["rkf"]], [])
        self.assertEqual(self.by["dog-swiss-hound-schwyz-hound"]["name_ru"], "Швицкая гончая")
        own = [i for i, b in self.by.items() if b["species"] in ("dog", "cat") and b["kind"] in ("breed", "variety")
               and b["name_ru"] and not b["sources"]["name_ru"].startswith("http")]
        self.assertGreaterEqual(len(own), 21)  # в 1.0 переводов было 21, в 1.1 их больше; любой помечен в источнике
        self.assertTrue(all("translated by BioVet" in self.by[i]["sources"]["name_ru"] for i in own))

    def test_bird_and_rodent_breeds_1_2(self):
        # 1.2: породы голубей, кур, уток, гусей, индеек, перепелов, цесарок крепятся к домашней форме вида
        kids = lambda p: [b for b in self.by.values() if b["parent"] == p and b["kind"] == "breed"]
        for parent, least in (("bird-domestic-pigeon", 800), ("bird-chicken", 600), ("bird-domestic-goose", 100), ("bird-domestic-duck", 60),
                              ("bird-domestic-turkey", 40), ("bird-japanese-quail", 10), ("bird-helmeted-guinea-fowl", 4)):
            self.assertGreaterEqual(len(kids(parent)), least, parent)
        self.assertEqual(self.by["bird-chicken-orpington"]["name_ru"], "Орпингтон")
        self.assertEqual(self.by["bird-duck-orpington"]["name_ru"], "Утка орпингтон")  # одно написание — одной записи
        # имя, занятое другим видом, у породы птиц идёт со словом вида: «Maltese» остаётся мальтийской болонкой
        self.assertEqual(self.by["bird-pigeon-maltese"]["name_en"], "Maltese pigeon")
        # «дамбо» переехало с общей «Крысы» на свою запись, «африканский карликовый ёж» — на белобрюхого ежа
        self.assertNotIn("дамбо", self.by["small_pet-rat"]["aliases_ru"])
        self.assertEqual(self.by["small_pet-rat-dumbo"]["parent"], "small_pet-rat")
        self.assertIn("Африканский карликовый ёж", self.by["small_pet-four-toed-hedgehog"]["aliases_ru"])
        # промышленных кроссов в наборе нет
        names = {(b["name_en"] or "").lower() for b in self.by.values()}
        self.assertFalse(names & {"hy-line brown", "lohmann brown", "ross 308", "cobb 500"})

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


class Released(unittest.TestCase):
    """Готовые файлы: числа и версии сходятся между собой. Папка build/ не нужна — идёт и в CI."""
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((ROOT / "data" / "breeds.json").read_text(encoding="utf-8"))
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_versions_agree(self):
        v = self.doc["meta"]["version"]
        cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertEqual({B.VERSION, json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"],
                          re.search(r"^version: (\S+)$", cff, re.M).group(1)}, {v})
        self.assertTrue(cff.startswith("cff-version: 1.2.0\n"))  # версия формата CFF, а не набора
        self.assertIn("## Что изменилось в %s\n" % v, self.readme)

    def test_readme_numbers(self):
        b = self.doc["breeds"]
        live = [x for x in b if not x["deprecated"]]  # заменённые записи в счёт не идут
        num = lambda n: "{:,}".format(n).replace(",", " ")  # noqa: E731
        health = next(s for s in self.doc["meta"]["sources"] if s["name"] == "breed-health-reference")["version"]
        for text in ("%s записей" % num(len(b)), "остальные %s" % num(len(live)), "%d пород, признанных только РКФ" % sum(1 for x in b if x["rkf"] and x["rkf"]["national"]),
                     "их %s;" % num(sum("translated by BioVet" in x["sources"].get("name_ru", "") for x in live)),
                     "у %d записей русского названия нет" % sum(not x["name_ru"] for x in live),
                     "%d записей набора; сверено с её выпуском %s" % (sum(bool(x["health_ref"]) for x in b), health)):
            self.assertIn(text.lower(), self.readme.lower())
        self.assertIn("{:,} records in version {}".format(len(b), self.doc["meta"]["version"].rsplit(".", 1)[0]), self.readme)


if __name__ == "__main__":
    unittest.main()
