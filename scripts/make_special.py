#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Служебные записи набора → curated/special.json: метис, «не указана», группы «порода не уточнена»,
дизайнерские помеси, записи уровня вида для экзотов. Это решения составителя, а не факты реестров:
в sources у них стоит «curated». Правится здесь, файл пересобирается: python3 scripts/make_special.py
"""
import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parents[1] / "curated" / "special.json"
CUR = "curated by BioVet (common name, not a registry fact)"


def rec(id, kind, species, ru, en, **kw):
    r = {"id": id, "kind": kind, "species": species, "name_ru": ru, "name_en": en, "sources": {"name_ru": CUR, "name_en": CUR}}
    r.update(kw)
    return r


def group(species, key, ru, en, members, aliases_ru=(), aliases_en=()):
    return rec("%s-group-%s" % (species, key), "group", species, ru + " (порода не уточнена)", en + " (unspecified)",
               members=list(members), aliases_ru=[ru] + list(aliases_ru), aliases_en=[en] + list(aliases_en))


def designer(key, ru, en, parents, aliases_ru=(), aliases_en=()):
    return rec("dog-designer-" + key, "designer", "dog", ru, en, parents=list(parents), aliases_ru=list(aliases_ru), aliases_en=list(aliases_en))


def sp(species, key, ru, en, aliases_ru=(), aliases_en=()):
    return rec("%s-%s" % (species, key), "species", species, ru, en, aliases_ru=list(aliases_ru), aliases_en=list(aliases_en))


RECORDS = [
    rec("mix", "mix", "other", "Метис", "Mixed breed",
        aliases_ru=["беспородная", "беспородный", "без породы", "микс", "полукровка", "б/п", "дворняга", "дворняжка", "помесь", "домашняя", "домашняя кошка",
                    "домашняя короткошёрстная", "домашняя длинношёрстная", "полуперс"],
        aliases_en=["mongrel", "mutt", "crossbreed", "mixed", "mix", "cross", "domestic shorthair", "domestic longhair", "house cat", "moggy"]),
    rec("unknown", "unknown", "other", "Порода не указана", "Unknown",
        aliases_ru=["не указана", "не указано", "неизвестно", "неизвестна", "нет данных"], aliases_en=["not specified", "n/a"]),

    # ── собаки: название обозначает несколько пород ──────────────────────────────────────────────────
    group("dog", "spitz", "Шпиц", "Spitz", ["dog-german-spitz", "dog-german-spitz-pomeranian", "dog-german-spitz-miniature-spitz",
                                             "dog-german-spitz-medium-size-spitz", "dog-german-spitz-giant-spitz", "dog-german-spitz-keeshond",
                                             "dog-japanese-spitz", "dog-finnish-spitz"]),
    group("dog", "shepherd", "Овчарка", "Shepherd dog", ["dog-german-shepherd-dog", "dog-east-european-shepherd", "dog-caucasian-shepherd-dog",
                                                         "dog-central-asia-shepherd-dog", "dog-belgian-shepherd-dog", "dog-white-swiss-shepherd-dog",
                                                         "dog-south-russian-shepherd-dog", "dog-australian-shepherd"], aliases_en=["Sheepdog"]),
    group("dog", "welsh-corgi", "Вельш-корги", "Welsh Corgi", ["dog-welsh-corgi-pembroke", "dog-welsh-corgi-cardigan"], aliases_ru=["корги"], aliases_en=["Corgi"]),
    group("dog", "cocker-spaniel", "Кокер-спаниель", "Cocker Spaniel", ["dog-english-cocker-spaniel", "dog-american-cocker-spaniel"], aliases_ru=["кокер"]),
    group("dog", "fox-terrier", "Фокстерьер", "Fox Terrier", ["dog-fox-terrier-smooth", "dog-fox-terrier-wire"], aliases_ru=["фокс"]),
    group("dog", "collie", "Колли", "Collie", ["dog-collie-rough", "dog-collie-smooth", "dog-border-collie", "dog-bearded-collie"]),
    group("dog", "laika", "Лайка", "Laika", ["dog-west-siberian-laika", "dog-east-siberian-laika", "dog-russian-european-laika", "dog-yakutian-laika"]),
    group("dog", "retriever", "Ретривер", "Retriever", ["dog-labrador-retriever", "dog-golden-retriever", "dog-flat-coated-retriever",
                                                         "dog-curly-coated-retriever", "dog-chesapeake-bay-retriever", "dog-nova-scotia-duck-tolling-retriever"]),
    group("dog", "pinscher", "Пинчер", "Pinscher", ["dog-miniature-pinscher", "dog-german-pinscher", "dog-affenpinscher", "dog-austrian-pinscher"]),
    group("dog", "swiss-mountain-dog", "Зенненхунд", "Swiss mountain dog", ["dog-bernese-mountain-dog", "dog-great-swiss-mountain-dog",
                                                                         "dog-appenzell-cattle-dog", "dog-entlebuch-cattle-dog"]),
    # «Бульдог» и «Шнауцер» группами не заведены: у РКФ это официальные названия пород FCI 149 и 182.
    # «терьер», «спаниель», «болонка», «гончая», «борзая», «легавая», «мастиф» — членов десятки; без members нельзя,
    # поэтому берём самые частые в России (в README сказано, что members — не полный перечень)
    group("dog", "terrier", "Терьер", "Terrier", ["dog-yorkshire-terrier", "dog-jack-russell-terrier", "dog-west-highland-white-terrier",
                                                   "dog-american-staffordshire-terrier", "dog-staffordshire-bull-terrier", "dog-bull-terrier",
                                                   "dog-fox-terrier-smooth", "dog-fox-terrier-wire", "dog-scottish-terrier", "dog-airedale-terrier"]),
    group("dog", "spaniel", "Спаниель", "Spaniel", ["dog-english-cocker-spaniel", "dog-american-cocker-spaniel", "dog-english-springer-spaniel",
                                                     "dog-cavalier-king-charles-spaniel", "dog-king-charles-spaniel"]),
    group("dog", "bolonka", "Болонка", "Bichon-type dog", ["dog-maltese", "dog-bichon-frise", "dog-bolognese", "dog-havanese", "dog-russkaya-tsvetnaya-bolonka"]),

    group("dog", "toy-terrier", "Той-терьер", "Toy Terrier", ["dog-russian-toy", "dog-english-toy-terrier-black-and-tan"], aliases_ru=["тойтерьер", "той"]),
    group("dog", "griffon", "Гриффон", "Griffon", ["dog-griffon-bruxellois", "dog-griffon-belge", "dog-petit-brabancon",
                                                   "dog-wire-haired-pointing-griffon-korthals", "dog-petit-basset-griffon-vendeen"], aliases_ru=["грифон"]),
    group("dog", "staffordshire", "Стаффорд", "Staffordshire", ["dog-american-staffordshire-terrier", "dog-staffordshire-bull-terrier"]),
    group("dog", "dogue", "Дог", "Dogue / Dane type", ["dog-great-dane", "dog-dogue-de-bordeaux", "dog-dogo-argentino", "dog-presa-canario"]),
    group("dog", "sighthound", "Борзая", "Sighthound", ["dog-borzoi-russian-hunting-sighthound", "dog-greyhound", "dog-whippet", "dog-italian-sighthound",
                                                        "dog-saluki", "dog-afghan-hound", "dog-chortai", "dog-taigan", "dog-polish-greyhound", "dog-spanish-greyhound",
                                                        "dog-hungarian-greyhound", "dog-south-russian-steppe-sighthound"]),
    group("dog", "setter", "Сеттер", "Setter", ["dog-irish-red-setter", "dog-english-setter", "dog-gordon-setter", "dog-irish-red-and-white-setter"]),

    # ── кошки ──────────────────────────────────────────────────────────────────────────────────────
    group("cat", "scottish", "Шотландская", "Scottish", ["cat-scottish-fold", "cat-scottish-straight", "cat-highland-fold", "cat-highland-straight"],
          aliases_ru=["шотландская кошка", "скоттиш"]),
    group("cat", "british", "Британская", "British", ["cat-british-shorthair", "cat-british-longhair"], aliases_ru=["британская кошка", "британец"]),
    group("cat", "sphynx", "Сфинкс", "Sphynx (type)", ["cat-canadian-sphynx", "cat-don-sphynx", "cat-peterbald"]),
    group("cat", "burmese", "Бурманская", "Burmese (type)", ["cat-burmese-european", "cat-burmese-american"], aliases_ru=["бурманская кошка", "бурма"]),
    group("cat", "bobtail", "Бобтейл", "Bobtail", ["cat-kurilian-bobtail", "cat-kurilian-bobtail-longhair", "cat-mekong-bobtail", "cat-japanese-bobtail", "cat-japanese-bobtail-longhair",
                                                   "cat-karelian-bobtail", "cat-karelian-bobtail-longhair", "cat-american-bobtail-shorthair", "cat-american-bobtail-longhair"]),

    # ── дизайнерские помеси: не породы ──────────────────────────────────────────────────────────────────
    designer("cavapoo", "Кавапу", "Cavapoo", ["dog-cavalier-king-charles-spaniel", "dog-poodle"], aliases_en=["Cavoodle"]),
    designer("cockapoo", "Кокапу", "Cockapoo", ["dog-american-cocker-spaniel", "dog-english-cocker-spaniel", "dog-poodle"], aliases_ru=["какапу"]),
    designer("labradoodle", "Лабрадудль", "Labradoodle", ["dog-labrador-retriever", "dog-poodle"]),
    designer("goldendoodle", "Голдендудль", "Goldendoodle", ["dog-golden-retriever", "dog-poodle"]),
    designer("maltipoo", "Мальтипу", "Maltipoo", ["dog-maltese", "dog-poodle"]),
    designer("pomsky", "Помски", "Pomsky", ["dog-german-spitz-pomeranian", "dog-siberian-husky"]),
    designer("pomchi", "Помчи", "Pomchi", ["dog-german-spitz-pomeranian", "dog-chihuahua"]),
    designer("shih-poo", "Шипу", "Shih-poo", ["dog-shih-tzu", "dog-poodle"]),
    designer("chiweenie", "Чивини", "Chiweenie", ["dog-chihuahua", "dog-dachshund"]),

    # ── другие виды: в 1.0 — уровнем вида, породы — в 1.1 ───────────────────────────────────────────────
    sp("rabbit", "rabbit", "Кролик", "Rabbit", ["декоративный кролик", "карликовый кролик"], ["domestic rabbit"]),
    sp("ferret", "ferret", "Хорёк", "Ferret", ["фретка", "домашний хорёк"]),
    sp("small_pet", "guinea-pig", "Морская свинка", "Guinea pig", ["свинка морская"], ["cavy"]),
    sp("small_pet", "rat", "Крыса", "Rat", ["декоративная крыса", "крыса декоративная"], ["fancy rat"]),
    sp("small_pet", "marmot", "Сурок", "Marmot"),
    sp("small_pet", "mouse", "Мышь", "Mouse", ["декоративная мышь"], ["fancy mouse"]),
    sp("small_pet", "hamster", "Хомяк", "Hamster", ["хомячок"]),
    sp("small_pet", "syrian-hamster", "Сирийский хомяк", "Syrian hamster", ["сирийский хомячок"], ["golden hamster"]),
    sp("small_pet", "djungarian-hamster", "Джунгарский хомяк", "Djungarian hamster", ["джунгарик", "джунгарский хомячок"], ["winter white dwarf hamster"]),
    sp("small_pet", "chinchilla", "Шиншилла", "Chinchilla"),
    sp("small_pet", "degu", "Дегу", "Degu"),
    sp("small_pet", "gerbil", "Песчанка", "Gerbil"),
    sp("small_pet", "chipmunk", "Бурундук", "Chipmunk"),
    sp("small_pet", "squirrel", "Белка", "Squirrel"),
    sp("small_pet", "hedgehog", "Ёж", "Hedgehog", ["африканский ёж", "африканский карликовый ёж", "ушастый ёж", "ёжик"], ["African pygmy hedgehog"]),
    sp("small_pet", "sugar-glider", "Сахарный поссум", "Sugar glider", ["сахарная сумчатая летяга"]),
    sp("bird", "budgerigar", "Волнистый попугай", "Budgerigar", ["волнистый попугайчик", "волнистик"], ["budgie"]),
    sp("bird", "cockatiel", "Корелла", "Cockatiel", ["нимфа"]),
    sp("bird", "lovebird", "Неразлучник", "Lovebird", ["неразлучники"]),
    sp("bird", "pheasant", "Фазан", "Pheasant", ["обыкновенный фазан"], ["common pheasant"]),
    sp("bird", "guineafowl", "Цесарка", "Guineafowl", [], ["guinea fowl"]),
    sp("bird", "peafowl", "Павлин", "Peafowl", [], ["peacock"]),
    sp("bird", "parrot", "Попугай", "Parrot", ["попугай (другие)"]),
    sp("bird", "cockatoo", "Какаду", "Cockatoo"),
    sp("bird", "grey-parrot", "Жако", "Grey parrot", ["серый попугай"], ["African grey parrot"]),
    sp("bird", "macaw", "Ара", "Macaw"),
    sp("bird", "amazon-parrot", "Амазон", "Amazon parrot"),
    sp("bird", "ring-necked-parakeet", "Ожереловый попугай", "Ring-necked parakeet", ["ожереловый"]),
    sp("bird", "rosella", "Розелла", "Rosella"),
    sp("bird", "kakariki", "Какарик", "Kakariki", ["какарики"]),
    sp("bird", "conure", "Пиррура", "Conure", ["аратинга", "солнечная аратинга"]),
    sp("bird", "monk-parakeet", "Попугай-монах", "Monk parakeet", ["калита", "монах"], ["quaker parrot"]),
    sp("bird", "canary", "Канарейка", "Canary"),
    sp("bird", "finch", "Амадина", "Finch", ["амадин", "зебровая амадина"], ["zebra finch"]),
    sp("bird", "pigeon", "Голубь", "Pigeon"),
    sp("bird", "chicken", "Курица", "Chicken", ["петух"]),
    sp("bird", "duck", "Утка", "Duck"),
    sp("bird", "goose", "Гусь", "Goose"),
    sp("bird", "quail", "Перепел", "Quail"),
    sp("bird", "owl", "Сова", "Owl"),
    sp("bird", "wild-bird", "Дикая птица", "Wild bird", ["ворона", "воробей", "синица", "стриж", "галка", "грач", "скворец", "дрозд"]),
    sp("reptile", "turtle", "Черепаха", "Turtle", ["красноухая черепаха", "сухопутная черепаха", "среднеазиатская черепаха"], ["tortoise", "red-eared slider"]),
    sp("reptile", "snake", "Змея", "Snake", ["змеи", "полоз", "питон", "удав"]),
    sp("reptile", "lizard", "Ящерица", "Lizard"),
    sp("reptile", "bearded-dragon", "Бородатая агама", "Bearded dragon"),
    sp("reptile", "gecko", "Геккон", "Gecko", ["эублефар", "пятнистый эублефар"], ["leopard gecko"]),
    sp("reptile", "chameleon", "Хамелеон", "Chameleon"),
    sp("reptile", "iguana", "Игуана", "Iguana"),
    sp("other", "axolotl", "Аксолотль", "Axolotl"),
    sp("other", "frog", "Лягушка", "Frog"),
    sp("other", "raccoon", "Енот", "Raccoon", ["енот-полоскун", "полоскун"]),
    sp("other", "meerkat", "Сурикат", "Meerkat"),
    sp("other", "monkey", "Обезьяна", "Monkey", ["игрунка", "мармозетка", "макака"]),
    sp("other", "lemur", "Лемур", "Lemur"),
    sp("other", "mink", "Норка", "Mink"),
    sp("other", "goat", "Коза", "Goat", ["козёл"]),
    sp("other", "sheep", "Овца", "Sheep", ["баран (овца)"]),
    sp("other", "pig", "Свинья", "Pig", ["мини-пиг", "минипиг"], ["mini pig"]),
    sp("other", "horse", "Лошадь", "Horse", ["конь", "пони"]),
    sp("other", "donkey", "Осёл", "Donkey"),
]

# Строки таблицы WCF, которым нужно своё имя или вид записи.
WCF_OVERRIDES = {
    "SIB": {"name_en": "Siberian", "aliases_en": ["Siberian Cat"]},  # «Siberian Cat / Neva Masquerade»: невская — отдельной записью ниже
    # id вечный, поэтому в нём принятое название породы, а не внутреннее имя строки таблицы WCF
    "BAL": {"id": "cat-balinese", "name_en": "Balinese", "aliases_en": ["Siamese Longhair"]},
    "KKH": {"id": "cat-european-shorthair", "name_en": "European Shorthair", "aliases_en": ["Celtic"]},
    "BSH": {"id": "cat-brazilian-shorthair", "name_en": "Brazilian Shorthair", "aliases_en": ["Brasilian Shorthair"]},
    "LPS": {"id": "cat-laperm", "name_en": "LaPerm", "aliases_en": ["La Perm"]},
    # у WCF голое «Aphrodite's Giant» — длинношёрстная, а у остальных пород голое название — короткошёрстная: пишем шерсть явно
    "APL": {"id": "cat-aphrodites-giant-longhair", "name_en": "Aphrodite's Giant Longhair", "aliases_en": ["Aphrodite's Giant"]},
    "HAV": {"name_en": "Havana", "aliases_en": ["Havana Brown"]},  # «Havana (Suffolk / Havana Brown)»: Suffolk у CFA и LOOF — другая порода
    "PER": {"name_en": "Persian", "aliases_en": []},  # «Persian / Colourpoint Himalayan»: гималайская — отдельной записью ниже
}
RECORDS.append({"id": "cat-neva-masquerade", "kind": "variety", "species": "cat", "name_ru": None, "name_en": "Neva Masquerade", "parent": "cat-siberian",
                "cat_registries": {"wcf": True, "fife": True, "tica": None, "cfa": None},
                "sources": {"name_en": "https://fifeweb.org/cats/breeds/", "cat_registries": "https://wcf.de/pdf-en/WCF-EMS_EN.pdf ; https://fifeweb.org/cats/breeds/"}})
# У WCF, FIFe и CFA гималайская — окрасная группа перса, у TICA — своя порода; QID и русское название придут решением wd-extra.
RECORDS.append({"id": "cat-himalayan", "kind": "variety", "species": "cat", "name_ru": None, "name_en": "Himalayan", "parent": "cat-persian",
                "aliases_en": ["Colourpoint Himalayan"], "cat_registries": {"wcf": True, "fife": None, "tica": None, "cfa": None},
                "sources": {"name_en": "https://www.wikidata.org/wiki/Q42959", "cat_registries": "https://wcf.de/pdf-en/WCF-EMS_EN.pdf"}})

if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"records": RECORDS, "wcf_overrides": WCF_OVERRIDES}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("curated/special.json: записей %d" % len(RECORDS))
