# pet-breed-crosswalk

**Одна порода — один номер.** Открытая таблица соответствия пород домашних животных: международный номер FCI, признание РКФ, WCF, FIFe, TICA и CFA, элемент Wikidata, русские и английские названия и то, как люди пишут породу на самом деле. Плюс нормализатор: «йорк», «Ёркширский терьер», «Yorkshire Terrier» → `dog-yorkshire-terrier`.

> *Breed crosswalk for dogs and cats: one stable id per breed, mapped to FCI numbers, RKF (Russian Kynological Federation), WCF / FIFe / TICA / CFA recognition and Wikidata, with Russian and English names and real-world spellings, plus a tiny dependency-free normalizer (Python and JS). [English version below](#english).*

## Зачем

В каждой ветклинике, приюте и страховой свой список пород: «Йорк», «йорк.терьер», «Йоркширский», «York». Сравнить данные двух клиник или посчитать заболеваемость по породе нельзя, пока строки не сведены к одному справочнику. Готового открытого справочника, в котором сходятся российские и международные названия, мы не нашли и собрали свой.

## Что внутри

3 595 записей (в версии 1.0 было 697; ни один прежний номер не изменился).

| | Записей | Что это |
|---|---|---|
| Породы собак | 805 | все 364 породы FCI, 29 пород, признанных только РКФ, породы кеннел-клубов США, Великобритании, Канады, Австралии и ЮАР (AKC, UKC, The Royal Kennel Club, CKC, Dogs Australia, KUSA), национальные породы Европы, бывшего СССР, Азии, Африки и Латинской Америки, у которых нашёлся реестр или стандарт, и вымершие породы |
| Разновидности собак | 71 | например, померанский шпиц внутри немецкого шпица |
| Помеси собак | 241 | мальтипу, кавапу, лабрадудель… у каждой — две родительские породы набора |
| Породы кошек | 180 | 104 строки таблицы кодов WCF со сверкой по FIFe, CFA и TICA, породы других фелинологических систем и экспериментальные |
| Разновидности и помеси кошек | 12 | невская маскарадная, гималайская… |
| Кролики | 236 | 235 пород — ARBA, British Rabbit Council, немецкий ZDRK, французская FFC, Швейцария, госреестр селекционных достижений России |
| Морские свинки, крысы, мыши, хомяки | 64 | породы и разновидности, которыми их называют владельцы |
| Птицы | 846 | 796 видов (попугаи, певчие, хищные, домашняя птица, дикие птицы, которых приносят в клинику) и 50 пород канареек и других |
| Рептилии | 462 | виды ящериц, змей, черепах, гекконов и хамелеонов |
| Амфибии, беспозвоночные и прочие | 463 | лягушки, тритоны, аксолотль, пауки-птицееды, богомолы, палочники, улитки, раки-отшельники, осёл… |
| Мелкие млекопитающие и мини-пиги | 189 | виды (дегу, шиншилла, хорёк, ёж, сурикат…) и 18 пород мини-пигов |
| «Порода не уточнена» | 24 | «шпиц», «овчарка», «шотландская»: слово подходит нескольким породам |
| Служебные | 2 | `mix` — метис, `unknown` — порода не указана |

Файлы:

- [`data/breeds.json`](data/breeds.json) — всё, с источником каждого поля;
- [`data/breeds.csv`](data/breeds.csv) — плоская таблица;
- [`data/aliases.csv`](data/aliases.csv) — все написания: `spelling, lang, species, id`.

```json
{
  "id": "dog-german-spitz-pomeranian",
  "kind": "variety",
  "species": "dog",
  "name_ru": "Померанский шпиц",
  "name_en": "Pomeranian",
  "parent": "dog-german-spitz",
  "fci": { "number": 97, "group": 5, "section": 4, "status": "definitive" },
  "country": "DE",
  "wikidata": "Q39579",
  "status": "recognized",
  "clubs": { "AKC": "https://www.akc.org/dog-breeds/pomeranian/", "…": "…" },
  "vbo": "VBO:0201043",
  "health_ref": "pomeranskiy-shpic",
  "aliases_ru": ["Карликовый шпиц", "Цвергшпиц"],
  "sources": { "fci": "https://www.fci.be/en/nomenclature/GERMAN-SPITZ-97.html", "…": "…" }
}
```

## Нормализатор

Без зависимостей, одинаковый на Python (3.9+) и JavaScript (Node 18+).

```python
from normalize import normalize

normalize("Скотиш Фолд", "cat")   # {'id': 'cat-scottish-fold', 'kind': 'breed', 'how': 'fuzzy'}
normalize("шпиц", "dog")          # {'id': 'dog-group-spitz', 'kind': 'group', 'how': 'alias'}
normalize("б/п", "dog")           # {'id': 'mix', 'kind': 'mix', 'how': 'alias'}
normalize("бегемот", "dog")       # None
```

```js
import { normalize } from "./normalize.mjs";
normalize("йорк", "dog"); // { id: "dog-yorkshire-terrier", kind: "breed", how: "alias" }
```

Вид животного (`dog`, `cat`, `rabbit`, `small_pet`, `ferret`, `bird`, `reptile`, `other`) лучше указывать всегда: одно слово бывает породой у разных животных.

Поле `how` говорит, насколько верить результату:

| `how` | Что совпало | Доверие |
|---|---|---|
| `exact`, `alias` | название или известное написание | можно брать |
| `tokens` | те же слова в другом порядке или слитно («шпиц померанский»); для помеси — слово «метис», «микс», mix в любом месте строки | можно брать |
| `fuzzy` | опечатка в одну-две буквы | обычно верно, но просмотрите |
| `partial` | порода найдена по части слов, остальные не распознаны («лабрадор палевый») | без просмотра не берите: лишнее слово может означать другую породу |
| `empty` | пусто, прочерк, цифра | `unknown` |

Если строка подходит нескольким породам и подходящей группы нет, вернётся `None` / `null`: лучше ничего, чем чужая порода в карте животного. Так же — если в строке две породы («Golden Retriever/Poodle») или к слову, общему для многих пород, добавлено незнакомое («бельгийский мастиф»).

## Правила

- **Номера не меняются и не удаляются.** Ошибочная запись получает `deprecated: true` и `replaced_by`.
- **У каждого факта есть источник** в `sources`: у названий, номера и признания, страны, элемента Wikidata, статуса, латинского названия, номера VBO; у признания клубом источник — адрес в самом `clubs`. Не нашли источник — поле пустое. Разошлись источники — поле тоже пустое: у турецкого вана, например, нет страны.
- **Русское название.** Если оно опубликовано (стандарт РКФ, русская Википедия, госреестр, русские клубы), берём его со ссылкой. Если нет, у пород, разновидностей и помесей мы называем сами по традиции русской кинологии и фелинологии: страна прилагательным, видовое слово переводим («гончая», «овчарка»), собственное имя даём практической транскрипцией с языка оригинала, у помесей — транслитерацией («Лабрадудль»). Такие названия помечены в источнике словами `translated by BioVet`, их 854. У 14 записей названия нет совсем: у десяти мы не смогли проверить, как название читается на языке оригинала, у трёх любое название совпало бы с уже занятым (шепадудль, две британские породы кроликов), у одной нет оригинального названия. У видов экзотов русское название берём со страницы-источника; если на ней его нет дословно, название тоже помечено как наш перевод, а у 485 видов (в основном пауков и насекомых) русского названия нет.
- **`status`**: `recognized` — порода признана хотя бы одним реестром из `fci`, `rkf`, `clubs`, `cat_registries`; `unrecognized` — признания не нашли (так у всех помесей); `extinct` — вымерла; `experimental` — экспериментальная. Два последних всегда со ссылкой. У групп, видов и служебных записей статуса нет.
- **`clubs`** — признание национальными клубами: `{"AKC": "<страница породы>"}`. Собаки: AKC, UKC, The Royal Kennel Club (KC), CKC, Dogs Australia (ANKC), KUSA. Кошки: клубы из таблицы WCF (GCCF, LOOF, ACF, NZCF и другие). Кролики и морские свинки: ARBA, BRC, ZDRK, FFC, ACBA, British Cavy Council.
- **`cat_registries`**: `true` — реестр признаёт породу, `false` — породы нет в его списке, `null` — неизвестно. FIFe и CFA сверены по их собственным спискам, WCF — по её таблице кодов, TICA — по её действующим правилам (Standing Rules, июнь 2025; у каждого `false` — ссылка на копию документа).
- **`vbo`** — номер породы в [Vertebrate Breed Ontology](https://github.com/monarch-initiative/vertebrate-breed-ontology) (CC BY 4.0), 527 записей: сопоставлены по номеру FCI или по точному совпадению названия.
- **`latin`** — латинское название вида у видовых записей.
- **`members`** у групп — самые вероятные породы, а не полный перечень: терьеров десятки.
- **Написания** (`aliases_ru`, `aliases_en`) — только с внешним источником: Wikidata, Википедия, сами реестры и клубы, поиск нашего сайта, и поисковые запросы Яндекса, по которым люди приходят на страницы пород (данные Keys.so, декабрь 2026; в источнике — адрес страницы, частота не публикуется). Из нашей CRM написаний и цифр нет. В `aliases_en` лежат все написания латиницей, включая немецкие и чешские.
- **Длинношёрстные и короткошёрстные кошки** — отдельные записи там, где они отдельные у WCF. `-longhair` в номере — длинношёрстная, номер без уточнения — короткошёрстная.
- **Помесь** (`designer`) входит в набор, только если у неё есть устоявшееся название и обе родительские породы есть в наборе (`parents`). Лёрчер и лонгдог — типы собак, а не помеси двух пород, поэтому они записаны породами без признания.
- **Медицинских данных здесь нет.** `health_ref` ведёт в [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference), где предрасположенности проверены врачами.
- Помета `curated by BioVet` в источниках стоит у служебных записей: групп, помесей и видов. Это удобные корзины, а не факты из реестров.

## Как собрано

Источники на 12 декабря 2026 года: [номенклатура FCI](https://www.fci.be/en/Nomenclature/), [стандарты пород РКФ](https://info.rkf.online/), [таблица кодов WCF](https://wcf.de/pdf-en/WCF-EMS_EN.pdf), [список пород FIFe](https://fifeweb.org/cats/breeds/), [породы CFA](https://cfa.org/breeds/), правила TICA, списки пород [AKC](https://www.akc.org/dog-breeds/), [UKC](https://www.ukcdogs.com/breed-standards), [The Royal Kennel Club](https://www.royalkennelclub.com/search/breeds-a-to-z/), [CKC](https://www.ckc.ca/en/home/dog-breeds/), [Dogs Australia](https://dogsaustralia.org.au/BrowseBreed/browse-a-breed/), [KUSA](https://www.kusa.co.za/), [ARBA](https://arba.net/recognized-breeds/), British Rabbit Council, [ZDRK](https://www.standardfachkommission.de/), FFC, [Kleintiere Schweiz](https://www.kleintiere-schweiz.ch/), [госреестр селекционных достижений](https://gossortrf.ru/), British Cavy Council, ACBA, [AFRMA](https://www.afrma.org/), [Wikidata](https://www.wikidata.org/), [VBO](https://github.com/monarch-initiative/vertebrate-breed-ontology), статьи и списки Википедии на разных языках. Сам набор в Wikidata — [Q142468422](https://www.wikidata.org/wiki/Q142468422).

Собаки FCI и РКФ сведены по номеру FCI. Страну пород FCI берём только у FCI, пород РКФ — со страницы стандарта РКФ, остальных — из Wikidata; другая страна в другом источнике — поле пустое. Строки из 22 списков сведены с прежними записями по Wikidata, названиям и написаниям; что осталось спорным, решали вручную, и каждое решение проверял второй, независимый проход по первоисточникам. Русские названия, переведённые нами, тоже прошли вторую проверку: она поправила 24 из 225. Решения с обоснованиями лежат в [`curated/match_decisions.json`](curated/match_decisions.json) и [`curated/additions.json`](curated/additions.json).

Что спорно и как решено:

- **Порода или разновидность** — как в FCI: пять шпицев FCI 97 — разновидности одной породы, а бельгийские овчарки — одной FCI 15. У других клубов бывает иначе.
- **Слабо признанные породы** (армянский гампр, пхунсан, рюкю, украинский левкой, серенгети) включены, потому что у каждой нашёлся реестр или стандарт.
- **Гималайская кошка** — разновидность персидской, как у WCF; в TICA она самостоятельная порода.
- **«Британской вислоухой»** породы не существует, строка ведёт на шотландскую вислоухую.
- **Суффолк** — не другое название гаваны: решение версии 1.0 оставлено.

## Что не вошло

- **Список пород Dogs New Zealand**: сайт клуба запрещает автоматический обход (`robots.txt`), поэтому его данные не использованы.
- **Окрасы** разновидностями не считаются, даже если FCI перечисляет их отдельно.
- **Кормовые насекомые** (тараканы, сверчки, муравьи, жуки): это корм, а не пациенты.
- Национальные породы без реестра, стандарта или устойчивого описания и помеси с одной известной родительской породой.

## Сборка

```bash
python3 scripts/fetch_fci.py && python3 scripts/fetch_rkf.py && python3 scripts/fetch_wikidata.py && python3 scripts/fetch_cats.py
python3 scripts/make_special.py && python3 scripts/build.py
npm run validate && npm test
```

`fetch_cats.py` нужен PyMuPDF (таблица WCF — в PDF), остальному хватает стандартной библиотеки. Сборка откажется писать файл, если пропал хотя бы один прежний номер.

Нашли ошибку или не хватает написания — откройте issue со ссылкой на источник.

## Лицензия

Данные — [CC BY 4.0](LICENSE), код — [MIT](LICENSE-CODE). Ссылка: «Данные: сеть ветклиник БиоВет, bio.vet». Как цитировать — [`CITATION.cff`](CITATION.cff).

---

## English

**One breed, one id.** 3,595 records in version 1.1 (697 in 1.0; no earlier id changed): 805 dog breeds (all 364 FCI breeds, 29 RKF-only breeds, breeds of AKC, UKC, The Royal Kennel Club, CKC, Dogs Australia and KUSA, national and extinct breeds with a registry or standard), 71 dog varieties, 241 named dog crosses, 180 cat breeds and 12 cat varieties and crosses, 235 rabbit breeds, 64 guinea pig, rat, mouse and hamster breeds and varieties, 796 bird species and 50 canary and other bird breeds, 462 reptile species, 463 amphibian, invertebrate and other species, 189 small mammal species and mini-pig breeds, 24 “breed not specified” groups, plus `mix` and `unknown`.

Each record carries, where known, the FCI number, group and section, RKF / WCF / FIFe / TICA / CFA recognition, national club recognition (`clubs`, each with the club's breed page), `status` (recognized / unrecognized / extinct / experimental), country of origin, Wikidata QID, Vertebrate Breed Ontology id (`vbo`), Latin name for species, Russian and English names, and common spellings. Every fact has a source in `sources`; no source means `null`, and so does disagreement between sources. Where no Russian name is published we give our own, following Russian kennel and cat-fancy tradition, and mark it `translated by BioVet` (854 records); 14 records have no Russian name because we could not verify the reading. Spellings come from Wikidata, Wikipedia, the registries, our site search, and Yandex search queries leading to breed pages (Keys.so, December 2026; no frequencies published). Nothing comes from our clinic CRM. TICA `false` values are checked against the TICA Standing Rules (June 2025). The Dogs New Zealand list is not used: its site disallows automated access. A designer cross is included only when both parent breeds are in the set.

Ids are permanent. A wrong record is marked `deprecated` with `replaced_by`, never renamed or removed.

`normalize.py` and `normalize.mjs` map free-text breed strings to ids with no dependencies and give identical answers. Always pass the species when you know it. `how` tells you how far to trust the match: `exact`, `alias` and `tokens` (same words, other order) are safe; `fuzzy` (a one- or two-letter typo) is usually right; `partial` means only some of the words were recognised, so check it by eye. Any “mix”, “cross” or “mongrel” in the string gives the `mix` record. Ambiguous strings go to a group record (“spitz” → `dog-group-spitz`) or return nothing.

No medical data here: `health_ref` links to the vet-reviewed [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference).

Data: CC BY 4.0. Code: MIT. Maintained by [BioVet](https://bio.vet), a veterinary clinic network in Moscow. Wikidata item: [Q142468422](https://www.wikidata.org/wiki/Q142468422).
