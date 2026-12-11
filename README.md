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
| `tokens` | слова названия нашлись внутри строки, в другом порядке или слитно | обычно верно; просмотрите, если лишнее слово меняет смысл |
| `fuzzy` | опечатка в одну-две буквы | просмотрите глазами |
| `empty` | пусто, прочерк, цифра | `unknown` |

Если строка подходит нескольким породам и подходящей группы нет, вернётся `None` / `null`: лучше ничего, чем чужая порода в карте животного.

## Правила

- **Номера не меняются и не удаляются.** Ошибочная запись получает `deprecated: true` и `replaced_by`.
- **У каждого факта есть источник** в `sources`. Не нашли источник — поле пустое. Русского названия нет у 36 разновидностей собак и 33 пород кошек: берите `name_en` или название родительской породы. Разошлись источники — поле тоже пустое: у турецкого вана, например, нет страны.
- **`cat_registries`**: `true` — реестр признаёт породу, `false` — породы нет в его списке, `null` — неизвестно. FIFe и CFA сверены по их собственным спискам, WCF — по её таблице кодов. Сайт TICA закрыт для автоматических запросов, поэтому её признание известно только из таблицы WCF, а `false` у TICA не бывает.
- **`members`** у групп — самые вероятные породы, а не полный перечень: терьеров десятки.
- **`aliases_en`** — все написания латиницей, включая немецкие, чешские и другие названия.
- **Длинношёрстные и короткошёрстные кошки** — отдельные записи там, где они отдельные у WCF. Если у WCF название одно на обе, длину шерсти добавили мы: American Bobtail Longhair, American Bobtail Shorthair.
- **Медицинских данных здесь нет.** `health_ref` ведёт в [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference), где предрасположенности проверены врачами.
- Помета `curated by BioVet` в источниках стоит у служебных записей: групп, помесей и видов. Это удобные корзины, а не факты из реестров.

## Как собрано

Источники на 11 декабря 2026 года: [номенклатура FCI](https://www.fci.be/en/Nomenclature/), [стандарты пород РКФ](https://info.rkf.online/), [таблица кодов WCF](https://wcf.de/pdf-en/WCF-EMS_EN.pdf), [список пород FIFe](https://fifeweb.org/cats/breeds/), [породы CFA](https://cfa.org/breeds/), [Wikidata](https://www.wikidata.org/), перенаправления и статьи русской и английской Википедии.

Собаки FCI и РКФ сведены по номеру FCI. Страну пород FCI берём только у FCI, пород РКФ — со страниц стандартов РКФ, остальных — из Wikidata со сверкой по Википедии. Там, где совпадения по названию не хватало, решение принималось вручную и затем проверялось вторым, независимым проходом по первоисточникам; все решения с обоснованиями лежат в [`curated/match_decisions.json`](curated/match_decisions.json). Написания — в [`curated/aliases.json`](curated/aliases.json), у каждого указано, где оно встречается.

Что спорно и как решено:

- **Порода или разновидность** — как в FCI: пять шпицев FCI 97 — разновидности одной породы, а бельгийские овчарки — одной FCI 15. У других клубов бывает иначе.
- **Слабо признанные породы** (армянский гампр, пхунсан, рюкю, украинский левкой, серенгети) включены, если нашёлся хотя бы один реестр или стандарт. Ландрасы без стандарта не включены.
- **Гималайская кошка** — разновидность персидской, как у WCF и FIFe; в TICA она самостоятельная порода.
- **«Британской вислоухой»** породы не существует, строка ведёт на шотландскую вислоухую.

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

Each record carries the FCI number, group and section, RKF / WCF / FIFe / TICA / CFA recognition, country of origin, Wikidata QID, Russian and English names, common spellings, and a source URL for every field. Nothing is guessed: no source means `null`. Where sources disagree the field is `null` too. In `cat_registries`, `false` means the breed is missing from that registry's own list and `null` means unknown; TICA blocks automated access, so its recognition comes from the WCF table and is never `false`. `members` of a group lists the likeliest breeds, not all of them. `aliases_en` holds every Latin-script spelling, including German or Czech ones.

Ids are permanent. A wrong record is marked `deprecated` with `replaced_by`, never renamed or removed.

`normalize.py` and `normalize.mjs` map free-text breed strings to ids with no dependencies. Always pass the species when you know it. `how` tells you how far to trust the match: `exact` and `alias` are safe, `tokens` is usually right, `fuzzy` (a one- or two-letter typo) deserves a look. Ambiguous strings go to a group record (“spitz” → `dog-group-spitz`) or return nothing.

No medical data here: `health_ref` links to the vet-reviewed [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference).

Data: CC BY 4.0. Code: MIT. Maintained by [BioVet](https://bio.vet), a veterinary clinic network in Moscow.
