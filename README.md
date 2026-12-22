# pet-breed-crosswalk

**Одна порода — один номер.** Открытая таблица соответствия пород, морфов и видов животных, с которыми приходят в ветклинику: собаки и кошки, грызуны и кролики, лошади и скот, птицы, рептилии, рыбы и экзоты. Для каждой записи — международный номер FCI, признание РКФ, WCF, FIFe, TICA, CFA и национальных клубов, госреестр, элемент Wikidata, русские и английские названия и то, как люди пишут породу на самом деле. Плюс нормализатор: «йорк», «Ёркширский терьер», «Yorkshire Terrier» → `dog-yorkshire-terrier`.

> *Breed and species crosswalk for veterinary data: one stable id per breed, morph or species — dogs, cats, small mammals, rabbits, horses and livestock, birds, reptiles, fish and other exotics — mapped to FCI numbers, RKF (Russian Kynological Federation), WCF / FIFe / TICA / CFA, national clubs, state breed registers and Wikidata, with Russian and English names and real-world spellings, plus a tiny dependency-free normalizer (Python and JS). [English version below](#english).*

## Зачем

В каждой ветклинике, приюте и страховой свой список пород: «Йорк», «йорк.терьер», «Йоркширский», «York». Сравнить данные двух клиник или посчитать заболеваемость по породе нельзя, пока строки не сведены к одному справочнику. Готового открытого справочника, в котором сходятся российские и международные названия, мы не нашли и собрали свой.

## Что внутри

15 527 записей, столько же, сколько в 2.0 (в 1.2 было 5 434, в 1.1 — 3 595, в 1.0 — 697; ни один прежний номер не изменился). 22 записи заменены — см. «Правила»; в таблице — остальные 15 505.

| | Записей | Что это |
|---|---|---|
| Породы собак | 805 | все 364 породы FCI, 30 пород, признанных только РКФ, породы кеннел-клубов США, Великобритании, Канады, Австралии и ЮАР (AKC, UKC, The Royal Kennel Club, CKC, Dogs Australia, KUSA), национальные породы Европы, бывшего СССР, Азии, Африки и Латинской Америки, у которых нашёлся реестр или стандарт, и вымершие породы |
| Разновидности собак | 71 | например, померанский шпиц внутри немецкого шпица |
| Помеси собак | 241 | мальтипу, кавапу, лабрадудель… у каждой — две родительские породы набора |
| Породы кошек | 180 | 104 строки таблицы кодов WCF со сверкой по FIFe, CFA и TICA, породы других фелинологических систем и экспериментальные |
| Разновидности и помеси кошек | 12 | невская маскарадная, гималайская… |
| Кролики | 258 | 257 пород — ARBA, British Rabbit Council, немецкий ZDRK, французская FFC, Швейцария, госреестр селекционных достижений России, национальные списки |
| Лошади | 782 | 770 пород — госреестр России, ВНИИ коневодства, WBFSH, студбуки и национальные списки — и 12 общих записей: лошадь, пони, рысак, тяжеловоз, верховая, спортивная, скаковая… |
| Крупный рогатый скот | 600 | 596 пород — госреестр России, RBST, The Livestock Conservancy, испанский каталог MAPA, Breeds of Livestock (Университет штата Оклахома), национальные списки — и общие «корова», «зебу», «гаял», «мини-корова» |
| Овцы и козы | 1 319 | 705 пород овец и 609 пород коз (те же источники, клубы ADGA, British Goat Society, справочник «Мировое овцеводство»), общие «овца», «курдючная овца», «коза», «карликовая коза», «кашмирская коза» |
| Свиньи и мини-пиги | 229 | 225 пород, в том числе 18 пород мини-пигов, перенесённых из «прочих», и общие «свинья», «мини-пиг», «кабан» |
| Ослы, верблюды, ламы, олени, буйволы, яки | 121 | породы; сами виды — среди «прочих» |
| Пушные звери | 60 | породы норок, лисиц, песцов, соболей, нутрий, шиншилл и хорьков из госреестра России |
| Морские свинки, крысы, мыши, хомяки и другие | 70 | породы и разновидности, которыми их называют владельцы: рекс, сатин, дамбо, харли, сфинкс… |
| Окрасы и морфы грызунов и хорьков | 303 | декоративные крысы и мыши, шиншиллы (40 мутаций), хомяки (сирийский, Кэмпбелла, джунгарский, Роборовского), песчанки, хорьки, сахарные поссумы, дегу, ежи — по стандартам клубов (NFRS, The National Mouse Club…) |
| Породы голубей | 872 | Европейский перечень пород EE, немецкий BDRG, американская NPA, русские и советские породы (бойные, высоколётные, турманы, чайки, дутыши), породы из национальных списков |
| Породы кур | 694 | APA и ABA (США), Poultry Club of Great Britain, EE, BDRG, госреестр селекционных достижений России, национальные породы Европы, Азии, Африки и Америки |
| Породы гусей, уток, индеек, перепелов, цесарок | 256 | 117 гусей, 69 уток, 52 индейки, 14 пород перепелов, 4 породы цесарок — те же клубы и госреестр |
| Породы канареек и выставочный волнистый попугай | 51 | 50 пород канареек и выставочный тип волнистого попугая («чех») |
| Виды птиц | 1 390 | попугаи, певчие, хищные и совы, водоплавающие и околоводные, куриные, бегающие, дикие птицы России и СНГ, которых приносят в клинику; общие записи «лори», «лебедь», «синица», «ворона»… |
| Морфы птиц | 250 | мутации окраса волнистых попугайчиков, канареек, амадин, корелл, неразлучников, воробьиных попугайчиков, павлинов |
| Рыбы | 2 818 | аквариумные и прудовые виды и 127 общих записей родов и групп («барбус», «гурами», «сомик») |
| Формы рыб | 484 | линии медаки (124), кои, золотые рыбки, петушки, гуппи, дискусы, скалярии, пецилии, меченосцы… |
| Рептилии | 1 400 | виды ящериц, змей, черепах, гекконов, хамелеонов и крокодилов |
| Морфы рептилий | 680 | королевский питон (205), пятнистый эублефар, маисовый полоз, свиноносая змея (хогноз), геккон-бананоед, бородатая агама, императорский удав… |
| Амфибии, беспозвоночные и прочие | 1 265 | 1 203 вида — лягушки, тритоны, аксолотль, пауки-птицееды, скорпионы, богомолы, палочники, улитки, креветки, раки, экзотические и сельскохозяйственные млекопитающие — и 62 морфа (креветки, аксолотли, рогатки) |
| Мелкие млекопитающие | 268 | виды: дегу, шиншилла, хорёк, ёж, сурикат, сахарный поссум… |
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

Вид животного (`dog`, `cat`, `rabbit`, `small_pet`, `ferret`, `bird`, `reptile`, `fish`, `horse`, `cattle`, `sheep`, `goat`, `pig`, `other`) лучше указывать всегда: одно слово бывает названием у разных животных. «Мандаринка» — утка и рыба, «Бенгальская кошка» — порода и дикий вид, «Альпака» — лама и порода морской свинки: без вида на такие строки вернётся `None`.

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

- **Номера не меняются и не удаляются.** Ошибочная запись получает `deprecated: true` и `replaced_by`. В 2.0 так заменены 22 записи: у лошади, коровы, овцы, козы и свиньи появились свои виды набора, поэтому прежние `other-horse`, `other-goat`, `other-sheep`, `other-pig` ведут на `horse-horse`, `goat-goat`, `sheep-sheep`, `pig-pig`, а 18 пород мини-пигов `other-pig-…` — на `pig-…`.
- **У каждого факта есть источник** в `sources`: у названий, номера и признания, страны, элемента Wikidata, статуса, латинского названия, номера VBO; у признания клубом источник — адрес в самом `clubs`. Не нашли источник — поле пустое. Разошлись источники — поле тоже пустое: у турецкого вана, например, нет страны.
- **Русское название.** Если оно опубликовано (стандарт РКФ, русская Википедия, госреестр, русские клубы), берём его со ссылкой. Если нет, у пород, разновидностей и помесей мы называем сами по традиции русской кинологии и фелинологии: страна прилагательным, видовое слово переводим («гончая», «овчарка»), собственное имя даём практической транскрипцией с языка оригинала, у помесей — транслитерацией («Лабрадудль»). Такие названия помечены в источнике словами `translated by BioVet`, их 6 202; каждое прошло вторую проверку по страницам-источникам. Названия голубей сверены с русским переводом Европейского перечня пород А. М. Филичкина. Где источники расходятся в том, какому виду принадлежит русское название, оно остаётся у одного вида со ссылкой на источник, а второй получает наше название. У 663 записей русского названия нет: у 633 видов экзотов (385 рыб, 145 прочих — в основном беспозвоночные, 88 птиц, 13 рептилий, 2 мелких млекопитающих) его нет ни на одной странице-источнике, а у 30 пород название не установлено: чтение не проверить или любое название совпало бы с занятым (13 пород птиц, 8 пород лошадей и скота, 7 собак и 2 кролика). Порода птиц, лошадей или скота без русского названия входит в набор, только если её ведёт клуб или о ней есть элемент Wikidata; морф без русского названия не входит вовсе.
- **`status`**: `recognized` — порода признана хотя бы одним реестром из `fci`, `rkf`, `clubs`, `cat_registries`; `unrecognized` — признания не нашли (так у всех помесей); `extinct` — вымерла; `experimental` — экспериментальная. Два последних всегда со ссылкой. У групп, видов и служебных записей статуса нет.
- **`clubs`** — признание национальными клубами и реестрами: `{"AKC": "<страница породы>"}`. Собаки: AKC, UKC, The Royal Kennel Club (KC), CKC, Dogs Australia (ANKC), KUSA. Кошки: клубы из таблицы WCF (GCCF, LOOF, ACF, NZCF и другие). Кролики и морские свинки: ARBA, BRC, ZDRK, FFC, ACBA, British Cavy Council. Лошади и скот: `GOSREESTR` (госреестр селекционных достижений России), `VNIIK` (ВНИИ коневодства), WBFSH, RBST, The Livestock Conservancy (`TLC`), испанский каталог MAPA, ADGA, British Goat Society и другие.
- **`rkf`** — порода есть у РКФ: в стандартах на её сайте или в [номенклатуре пород](https://help.rkf.online/ru/knowledge_base/art/611/cat/487/prilozenie--1-nomenklatura-porod-priznannih-fci-i-rkf-s-klassifikaciej-po-razmeram). `national: true` значит «признана РКФ и не признана FCI», а не «российская»: среди таких пород чунцин, бивер-терьер, американский булли. Страна породы — в `country`.
- **`cat_registries`**: `true` — порода есть в списке реестра, `false` — в списке её нет, `null` — неизвестно. FIFe и CFA сверены по их собственным спискам, WCF — по её таблице кодов, TICA — по списку пород в её [правилах](https://web.archive.org/web/20241106103829/https://tica.org/wp-content/uploads/2024/08/Standing-Rules-Version-C-13-June-2024.pdf) (Standing Rules, 13 июня 2024 года, п. 701.4). Для TICA `true` — любой статус: чемпионская порода, новая (Advanced или Preliminary New Breed) или принятая только к регистрации; экспериментальный учёт TICA списком пород не считается; три разновидности (хвостатые мэнкс и кимрик, длинноногий менуэт) взяты со страниц пород её сайта. У каждого `false` — ссылка на копию документа.
- **`vbo`** — номер породы в [Vertebrate Breed Ontology](https://github.com/monarch-initiative/vertebrate-breed-ontology) (CC BY 4.0), 527 записей: сопоставлены по номеру FCI или по точному совпадению названия.
- **`latin`** — латинское название вида у видовых записей.
- **`members`** у групп — самые вероятные породы, а не полный перечень: терьеров десятки.
- **Морфы** (`kind: variety`, `parent` — вид) — наследуемые формы окраса, рисунка и чешуи, которые разводят и называют заводчики: у рептилий, рыб, декоративных птиц, грызунов, хорьков, амфибий и креветок. Название — вид и морф: «Королевский питон Пастель», «Медака Миюки»; окрас-прилагательное согласуется с видом женского рода — «Голубая декоративная крыса», «Янтарная медака». Природная окраска вида морфом не считается. Окрасы домашних крыс и мышей привязаны к декоративным «Крыса» и «Мышь», а не к диким «Серая крыса» и «Домовая мышь».
- **Вид экзотов входит в набор, если его держат люди**: подтверждение — в `sources.kept` (разрешительные списки животных для содержания Нидерландов и Бельгии, учёт зоопарков Zootierliste, торговля по FishBase и Seriously Fish, клубы и заводчики, любительское содержание и соколиная охота по Википедии).
- **Возраст и пол** — «телёнок», «тёлка», «вол», «баран», «ягнёнок», «поросёнок» — не отдельные записи, а написания у вида («Корова», «Овца», «Свинья»). Типы лошадей («пони», «рысак», «тяжеловоз»), «мини-пиг», «мини-корова», «карликовая коза» — общие записи, как «порода не уточнена».
- **Написания** (`aliases_ru`, `aliases_en`) — только с внешним источником: Wikidata, Википедия, сами реестры и клубы, поиск нашего сайта, и поисковые запросы Яндекса, по которым люди приходят на страницы пород (данные Keys.so, декабрь 2026; в источнике — адрес страницы, частота не публикуется). Из нашей CRM написаний и цифр нет. В `aliases_en` лежат все написания латиницей, включая немецкие и чешские.
- **Длинношёрстные и короткошёрстные кошки** — отдельные записи там, где они отдельные у WCF. `-longhair` в номере — длинношёрстная, номер без уточнения — короткошёрстная.
- **Помесь** (`designer`) входит в набор, только если у неё есть устоявшееся название и обе родительские породы есть в наборе (`parents`). Лёрчер и лонгдог — типы собак, а не помеси двух пород, поэтому они записаны породами без признания.
- **Медицинских данных здесь нет.** `health_ref` ведёт в [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference), где предрасположенности проверены врачами. Ссылка есть у 326 записей набора; сверено с её выпуском 1.2.0.
- Помета `curated by BioVet` в источниках стоит у служебных записей: групп, помесей и видов. Это удобные корзины, а не факты из реестров.

## Как собрано

Источники на 13 декабря 2026 года (номенклатура РКФ и правила TICA — на 22 декабря): [номенклатура FCI](https://www.fci.be/en/Nomenclature/), [стандарты пород РКФ](https://info.rkf.online/) и [номенклатура РКФ](https://help.rkf.online/ru/knowledge_base/art/611/cat/487/prilozenie--1-nomenklatura-porod-priznannih-fci-i-rkf-s-klassifikaciej-po-razmeram), [таблица кодов WCF](https://wcf.de/pdf-en/WCF-EMS_EN.pdf), [список пород FIFe](https://fifeweb.org/cats/breeds/), [породы CFA](https://cfa.org/breeds/), [правила TICA](https://web.archive.org/web/20241106103829/https://tica.org/wp-content/uploads/2024/08/Standing-Rules-Version-C-13-June-2024.pdf), списки пород [AKC](https://www.akc.org/dog-breeds/), [UKC](https://www.ukcdogs.com/breed-standards), [The Royal Kennel Club](https://www.royalkennelclub.com/search/breeds-a-to-z/), [CKC](https://www.ckc.ca/en/home/dog-breeds/), [Dogs Australia](https://dogsaustralia.org.au/BrowseBreed/browse-a-breed/), [KUSA](https://www.kusa.co.za/), [ARBA](https://arba.net/recognized-breeds/), British Rabbit Council, [ZDRK](https://www.standardfachkommission.de/), FFC, [Kleintiere Schweiz](https://www.kleintiere-schweiz.ch/), [госреестр селекционных достижений](https://gossortrf.ru/), British Cavy Council, ACBA, [AFRMA](https://www.afrma.org/), NFRS, списки пород птиц — [APA](https://amerpoultryassn.com/), ABA, [Poultry Club of Great Britain](https://www.poultryclub.org/), [Entente Européenne](https://www.entente-ee.com/) (ELRT 2013 и 2018 для голубей, перечни пород птицы), [BDRG](https://www.bdrg.de/), [NPA](https://npausa.com/), русский перевод Европейского перечня пород голубей А. М. Филичкина, книги «Голубеводство» (1987) и «Всё о голубях»; лошади и скот — госреестр, ВНИИ коневодства, [WBFSH](https://www.wbfsh.com/), [RBST](https://www.rbst.org.uk/), [The Livestock Conservancy](https://livestockconservancy.org/), каталог пород MAPA (Испания), [Breeds of Livestock](https://breeds.okstate.edu/) Университета штата Оклахома, справочник «Мировое овцеводство» (ЦНСХБ), БСЭ; виды птиц — [IOC World Bird List](https://www.worldbirdnames.org/) и его многоязычный список с русскими названиями, [Zootierliste](https://www.zootierliste.de/); рептилии — [The Reptile Database](https://reptile-database.reptarium.cz/), cherepahi.ru, клубы и заводчики морфов; рыбы — [FishBase](https://www.fishbase.se/) (берём только факты — латинское и обиходное название, отметку о торговле — со ссылкой на страницу вида, без текстов), [Seriously Fish](https://www.seriouslyfish.com/), aqvium.ru, систематические списки зоопарков ЕАРАЗА; разрешительные списки животных для содержания Нидерландов и Бельгии; [iNaturalist](https://www.inaturalist.org/) — как справочник отдельных названий; [Wikidata](https://www.wikidata.org/), [VBO](https://github.com/monarch-initiative/vertebrate-breed-ontology), статьи и списки Википедии на разных языках. Сам набор в Wikidata — [Q142468422](https://www.wikidata.org/wiki/Q142468422).

Собаки FCI и РКФ сведены по номеру FCI. Страну пород FCI берём только у FCI, пород РКФ — со страницы стандарта РКФ, остальных — из Wikidata; другая страна в другом источнике — поле пустое. Строки из 22 списков сведены с прежними записями по Wikidata, названиям и написаниям; что осталось спорным, решали вручную, и каждое решение проверял второй, независимый проход по первоисточникам. Русские названия, переведённые нами, тоже прошли вторую проверку: в 1.1 она поправила 24 из 225, в 2.0 её прошли 5 765 записей, у которых не было названия со страницы или источник был слабым. Решения с обоснованиями лежат в [`curated/match_decisions.json`](curated/match_decisions.json) и [`curated/additions.json`](curated/additions.json).

Что спорно и как решено:

- **Порода или разновидность** — как в FCI: пять шпицев FCI 97 — разновидности одной породы, а бельгийские овчарки — одной FCI 15. У других клубов бывает иначе.
- **Слабо признанные породы** (армянский гампр, пхунсан, рюкю, украинский левкой, серенгети) включены, потому что у каждой нашёлся реестр или стандарт.
- **Гималайская кошка** — разновидность персидской, как у WCF; в TICA она самостоятельная порода.
- **«Британской вислоухой»** породы не существует, строка ведёт на шотландскую вислоухую.
- **Суффолк** — не другое название гаваны: решение версии 1.0 оставлено.

## Что не вошло

- **Список пород Dogs New Zealand**: сайт клуба запрещает автоматический обход (`robots.txt`), поэтому его данные не использованы.
- **Окрасы** собак, кошек, кроликов, домашней птицы и скота разновидностями не считаются, даже если FCI перечисляет их отдельно (окрасы индеек, цесарок, узбекских голубей). Исключение с 2.0 — морфы экзотов и грызунов (см. «Правила»). Морфы, известные только по MorphMarket (сайт закрыт для автоматического чтения), и морфы без русского названия не вошли.
- **Промышленные кроссы и линии птицы** (Хайсекс, Ломан Браун, Росс 308, Кобб 500, кроссы и линии госреестра): это торговые названия гибридов, а не породы. Карликовая форма крупной породы кур отдельной записью не идёт; самостоятельные бентамки — идут.
- **Кормовые насекомые** (тараканы, сверчки, муравьи, жуки): это корм, а не пациенты.
- Национальные породы без реестра, стандарта или устойчивого описания и помеси с одной известной родительской породой.

## Что изменилось в 2.1.0

Новых записей нет, номера прежние.

Добавлено:

- `health_ref` — у 326 записей вместо 191. 120 ссылок ведут на породы, которые появились в breed-health-reference 1.2.0 (118 пород собак и кошек, сатиновый кролик, сатиновая морская свинка); 15 — на статьи, которые там были и раньше, но не были привязаны (хомяки, песчанка, морские свинки, кролики рекс и бабочка, леопардовый эублефар, континентальный той-спаниель).

Исправлено:

- **РКФ.** Финский шпиц и карельская лайка есть в номенклатуре РКФ, а в наборе стояло «неизвестно»: страниц стандарта у них на сайте РКФ нет. Записано, что именно значит `rkf.national` (см. «Правила»); сами значения не менялись.
- **TICA.** Поле сверено с её списком пород целиком. «Есть в списке» снято у восьми записей, которых там нет: эльф, бамбино, двельф, американский рингтейл, фолдекс и скукум (по две записи). «Есть в списке» поставлено одиннадцати, которые там стоят как новые или принятые только к регистрации: азиатская и гигант Афродиты (по две записи), европейская бурма, цейлонская, европейская, немецкий рекс, рагамаффин, сококе, йоркская шоколадная. Раньше такие статусы в одних записях считались признанием, а в других — нет. У длинношёрстной бурмы поставлено «неизвестно»: WCF называет её Tiffany, в списке TICA такая порода есть, но рядом отдельно стоит Chantilly.
- **Источники.** Копия правил TICA от июня 2025 года, на которую ссылались 52 записи, не открывается: веб-архив отдаёт вместо неё страницу с ошибкой. Теперь там ссылка на выпуск от 13 июня 2024 года, по нему всё и сверено. Чего в правилах нет, получило другой источник: «вымерла» у бристоля, шантильи и охос азулес, страна у хайлендера и охос азулес. У мандалая источник заменён на список TICA.
- **Написание** Cherubim — прежнее название рагамаффина, а не рэгдолла: перенесено.
- Числа в этом описании: названий с пометкой `translated by BioVet` 6 202, а не 6 181; пород грызунов 70, а не 69. В `CITATION.cff` исправлена версия формата.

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

**One breed, one id.** 15,527 records in version 2.1 (the same as in 2.0; 5,434 in 1.2, 3,595 in 1.1, 697 in 1.0; no earlier id changed). Dogs: 805 breeds (all 364 FCI breeds, 30 RKF-only breeds, AKC, UKC, The Royal Kennel Club, CKC, Dogs Australia and KUSA breeds, national and extinct breeds with a registry or standard), 71 varieties, 241 named crosses. Cats: 180 breeds, 12 varieties and crosses. Rabbits: 257 breeds. Horses: 770 breeds and 12 type records (pony, trotter, draught…). Cattle 596, sheep 705, goat 609 and pig 225 breeds (including mini-pigs), 121 donkey, camel, llama, deer, buffalo and yak breeds, 60 fur-farm breeds from the Russian state register. Birds: 872 pigeon, 694 chicken, 256 goose, duck, turkey, quail and guineafowl, 50 canary breeds, 1,390 species and 250 colour mutations. Fish: 2,818 aquarium and pond species and 484 varieties (124 medaka lines, koi, goldfish, bettas, guppies, discus…). Reptiles: 1,400 species and 680 morphs. Amphibians, invertebrates and other mammals: 1,203 species and 62 morphs. Small mammals: 268 species, 70 rodent breeds and 303 colour varieties (40 chinchilla mutations). Plus 24 “breed not specified” groups, `mix` and `unknown`.

Each record carries, where known, the FCI number, group and section, RKF / WCF / FIFe / TICA / CFA recognition, national club and state-register recognition (`clubs`, each with the club's page), `status` (recognized / unrecognized / extinct / experimental), country of origin, Wikidata QID, Vertebrate Breed Ontology id (`vbo`), Latin name for species, Russian and English names, and common spellings. Every fact has a source in `sources`; no source means `null`, and so does disagreement between sources. Exotic species are included only with evidence that people keep them (`sources.kept`: Dutch and Belgian lists of animals allowed as pets, Zootierliste zoo holdings, trade records in FishBase and Seriously Fish, breeder clubs). From FishBase we take facts only (Latin and common names, trade presence) with a link, no text. Where no Russian name is published we give our own, following Russian breed tradition, and mark it `translated by BioVet` (6,202 records, each second-checked); 663 records have no Russian name — 633 exotic species with no Russian name on any source page and 30 breeds whose reading we could not verify. A morph without a Russian name is not included. Morphs are named “species + morph”; dog, cat, rabbit, poultry and livestock colours are not varieties here, nor are commercial poultry hybrids and bantam versions of large fowl. Age and sex words (calf, ram, piglet) are spellings of the species record. Spellings come from Wikidata, Wikipedia, the registries, our site search, and Yandex search queries leading to breed pages (Keys.so, December 2026; no frequencies published). Nothing comes from our clinic CRM. The Dogs New Zealand list and MorphMarket are not used: their sites disallow automated access. A designer cross is included only when both parent breeds are in the set.

Ids are permanent. A wrong record is marked `deprecated` with `replaced_by`, never renamed or removed. In 2.0 horses, cattle, sheep, goats and pigs became species of their own: `other-horse`, `other-goat`, `other-sheep`, `other-pig` and 18 mini-pig breeds `other-pig-…` point to `horse-horse`, `goat-goat`, `sheep-sheep`, `pig-pig` and `pig-…`.

`normalize.py` and `normalize.mjs` map free-text breed strings to ids with no dependencies and give identical answers. Always pass the species when you know it (`dog`, `cat`, `rabbit`, `small_pet`, `ferret`, `bird`, `reptile`, `fish`, `horse`, `cattle`, `sheep`, `goat`, `pig`, `other`): the same word names different animals, and without the species such strings return nothing. `how` tells you how far to trust the match: `exact`, `alias` and `tokens` (same words, other order) are safe; `fuzzy` (a one- or two-letter typo) is usually right; `partial` means only some of the words were recognised, so check it by eye. Any “mix”, “cross” or “mongrel” in the string gives the `mix` record. Ambiguous strings go to a group record (“spitz” → `dog-group-spitz`) or return nothing.

`rkf.national: true` means “recognised by RKF but not by FCI”, not “Russian”: the Chongqing dog, Biewer terrier and American Bully are among them; the country of origin is in `country`. In `cat_registries`, `true` means the breed is in the registry's own list and `false` that it is not. For TICA the list is section 701.4 of its Standing Rules of 13 June 2024, and any status counts: championship, new breed or registration only.

No medical data here: `health_ref` (326 records) links to the vet-reviewed [breed-health-reference](https://github.com/Bio-Vet/breed-health-reference), checked against its release 1.2.0.

**2.1.0** adds no records. Added: 135 `health_ref` links. Corrected: RKF recognition of the Finnish Spitz and Karelian Laika; the TICA flag of 20 cat records, checked against TICA's full breed list (8 set to `false`, including Elf and Bambino; 11 registration-only or new breeds set to `true`; Burmese Longhair set to `null`); a dead link to the TICA rules in 52 records; sources of `status` and `country` that the rules did not support; one misplaced spelling.

Data: CC BY 4.0. Code: MIT. Maintained by [BioVet](https://bio.vet), a veterinary clinic network in Moscow. Wikidata item: [Q142468422](https://www.wikidata.org/wiki/Q142468422).
