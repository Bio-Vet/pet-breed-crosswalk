# pet-breed-crosswalk

**Одна порода — один номер.** Открытая таблица соответствия пород домашних животных: международный номер FCI, признание РКФ, WCF, FIFe, TICA и CFA, элемент Wikidata, русские и английские названия и то, как люди пишут породу на самом деле. Плюс нормализатор: «йорк», «Ёркширский терьер», «Yorkshire Terrier» → `dog-yorkshire-terrier`.

> *Breed crosswalk for dogs and cats: one stable id per breed, mapped to FCI numbers, RKF (Russian Kynological Federation), WCF / FIFe / TICA / CFA recognition and Wikidata, with Russian and English names and real-world spellings, plus a tiny dependency-free normalizer (Python and JS). [English version below](#english).*

## Зачем

В каждой ветклинике, приюте и страховой свой список пород: «Йорк», «йорк.терьер», «Йоркширский», «York». Сравнить данные двух клиник или посчитать заболеваемость по породе нельзя, пока строки не сведены к одному справочнику. Готового открытого справочника, в котором сходятся российские и международные названия, мы не нашли и собрали свой.

## Что внутри

697 записей.

| | Записей | Что это |
|---|---|---|
| Породы собак | 432 | все 364 породы FCI (20 из них признаны предварительно), 29 пород, признанных только РКФ, и 39 пород других кеннел-клубов |
| Разновидности собак | 62 | например, померанский шпиц внутри немецкого шпица |
| Породы кошек | 106 | 104 строки таблицы кодов WCF (саму WCF признаёт 92 из них), сверка со списками FIFe и CFA и две породы сверх таблицы |
| Разновидности кошек | 2 | невская маскарадная, гималайская |
| «Порода не уточнена» | 24 | «шпиц», «овчарка», «шотландская»: слово подходит нескольким породам |
| Помеси двух пород | 9 | мальтипу, кавапу, лабрадудель… |
| Остальные животные | 60 | на уровне вида: морская свинка, волнистый попугай, хорёк… |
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
- **У каждого факта есть источник** в `sources`: у названий, номера и признания, страны, элемента Wikidata. Не нашли источник — поле пустое. Исключение — русское название: у 20 кошачьих записей и одной собачьей опубликованного нет, мы перевели сами и пометили источник словами `translated by BioVet`. Разошлись источники — поле тоже пустое: у турецкого вана, например, нет страны.
- **`cat_registries`**: `true` — реестр признаёт породу, `false` — породы нет в его списке, `null` — неизвестно. FIFe и CFA сверены по их собственным спискам, WCF — по её таблице кодов. Сайт TICA закрыт для автоматических запросов, поэтому её признание известно только из таблицы WCF, а `false` у TICA не бывает.
- **`members`** у групп — самые вероятные породы, а не полный перечень: терьеров десятки.
- **Написания** (`aliases_ru`, `aliases_en`) взяты из трёх мест. У 693 из 908 указано в [`curated/aliases.json`](curated/aliases.json), где они встречаются: Wikidata, Википедия, поиск нашего сайта. 30 — вторые названия из самих реестров. Остальные 185 добавил составитель: обиходные слова у групп, видов и метисов и русские формы вроде «бенгальская длинношёрстная». В `aliases_en` лежат все написания латиницей, включая немецкие и чешские.
- **Длинношёрстные и короткошёрстные кошки** — отдельные записи там, где они отдельные у WCF. `-longhair` в номере — длинношёрстная, номер без уточнения — короткошёрстная. У American Bobtail и Aphrodite's Giant шерсть указана в обоих номерах, потому что у WCF так, без уточнения, названа и длинношёрстная.
- **Медицинских данных здесь нет.** `health_ref` ведёт в [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference), где предрасположенности проверены врачами.
- Помета `curated by BioVet` в источниках стоит у служебных записей: групп, помесей и видов. Это удобные корзины, а не факты из реестров.

## Как собрано

Источники на 11 декабря 2026 года: [номенклатура FCI](https://www.fci.be/en/Nomenclature/), [стандарты пород РКФ](https://info.rkf.online/), [таблица кодов WCF](https://wcf.de/pdf-en/WCF-EMS_EN.pdf), [список пород FIFe](https://fifeweb.org/cats/breeds/), [породы CFA](https://cfa.org/breeds/), [Wikidata](https://www.wikidata.org/), перенаправления и статьи русской и английской Википедии. Сам набор в Wikidata — [Q142468422](https://www.wikidata.org/wiki/Q142468422).

Собаки FCI и РКФ сведены по номеру FCI. Страну пород FCI берём только у FCI, пород РКФ — со страницы стандарта РКФ, если она там названа, остальных — из Wikidata. Карточки английской Википедии просмотрены для сверки: другая страна или несколько стран — поле пустое. Там, где совпадения по названию не хватало, решение принималось вручную и затем проверялось вторым, независимым проходом по первоисточникам; все решения с обоснованиями лежат в [`curated/match_decisions.json`](curated/match_decisions.json). 

Что спорно и как решено:

- **Порода или разновидность** — как в FCI: пять шпицев FCI 97 — разновидности одной породы, а бельгийские овчарки — одной FCI 15. У других клубов бывает иначе.
- **Слабо признанные породы** (армянский гампр, пхунсан, рюкю, украинский левкой, серенгети) включены, потому что у каждой нашёлся реестр или стандарт.
- **Гималайская кошка** — разновидность персидской, как у WCF; в TICA она самостоятельная порода.
- **«Британской вислоухой»** породы не существует, строка ведёт на шотландскую вислоухую.

## Что не вошло

- **Часть пород вне FCI и РКФ.** Мы просмотрели не все породы Wikidata, и набор здесь неполон. Нет, например, Bluetick Coonhound, Redbone Coonhound, Plott Hound, Mountain Cur, Treeing Tennessee Brindle, American Leopard Hound, Barbado da Terceira и Calupoh. Их можно добавить в следующих версиях, номера прежних записей от этого не изменятся.
- **Породы, признания которых мы не нашли**: африканис, валлийская овчарка, кули, минскин, ламбкин, эльф, двельф, «петербургская орхидея».
- **Окрасы** разновидностями не считаются, даже если FCI перечисляет их отдельно.
- **Породы кроликов, грызунов, птиц и рептилий** — пока только уровень вида.

Другой открытый справочник пород — [Vertebrate Breed Ontology](https://github.com/monarch-initiative/vertebrate-breed-ontology): он намного шире по видам животных, но русских названий в нём почти нет, а признания РКФ нет совсем.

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

**One breed, one id.** 697 records: all 364 FCI breeds (20 provisional), 29 breeds recognised only by the Russian Kynological Federation (RKF), 39 breeds of other kennel clubs, 62 dog varieties, 106 cat breeds and 2 varieties from the WCF EMS table cross-checked with FIFe, 24 “breed not specified” groups, 9 designer crosses, 60 species-level records for other pets, plus `mix` and `unknown`.

Each record carries the FCI number, group and section, RKF / WCF / FIFe / TICA / CFA recognition, country of origin, Wikidata QID, Russian and English names, and common spellings. Names, numbers, recognition, country and Wikidata links each have a source in `sources`, and no source means `null`. The one exception is the Russian name: 21 records had none published, so we translated them and marked the source `translated by BioVet`. Of the 908 spellings, 693 have a source in `curated/aliases.json`, 30 come from the registries themselves and 185 were added by the curator. Where sources disagree the field is `null` too. In `cat_registries`, `false` means the breed is missing from that registry's own list and `null` means unknown; TICA blocks automated access, so its recognition comes from the WCF table and is never `false`. `members` of a group lists the likeliest breeds, not all of them. `aliases_en` holds every Latin-script spelling, including German or Czech ones.

Ids are permanent. A wrong record is marked `deprecated` with `replaced_by`, never renamed or removed.

`normalize.py` and `normalize.mjs` map free-text breed strings to ids with no dependencies. Always pass the species when you know it. `how` tells you how far to trust the match: `exact`, `alias` and `tokens` (same words, other order) are safe; `fuzzy` (a one- or two-letter typo) is usually right; `partial` means only some of the words were recognised, so check it by eye. Any “mix”, “cross” or “mongrel” in the string gives the `mix` record. Ambiguous strings go to a group record (“spitz” → `dog-group-spitz`) or return nothing.

Not complete for breeds outside FCI and RKF: several AKC coonhounds and curs, among others, are missing for now. Rabbits, rodents, birds and reptiles are covered at species level only.

No medical data here: `health_ref` links to the vet-reviewed [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference).

Data: CC BY 4.0. Code: MIT. Maintained by [BioVet](https://bio.vet), a veterinary clinic network in Moscow. Wikidata item: [Q142468422](https://www.wikidata.org/wiki/Q142468422).
