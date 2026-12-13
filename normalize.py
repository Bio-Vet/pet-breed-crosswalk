# -*- coding: utf-8 -*-
"""pet-breed-crosswalk: любое написание породы → запись набора.

    from normalize import normalize
    normalize("йорк", "dog")            # {'id': 'dog-yorkshire-terrier', 'kind': 'breed', 'how': 'alias'}
    normalize("Абиссинская")            # None — без вида неоднозначно (кошка и морская свинка)
    normalize("Абиссинская", "cat")     # {'id': 'cat-abyssinian', ...}

Порядок: точное название → народное написание → «метис …» → те же слова в другом порядке или слитно → опечатка в одну-две
буквы → порода по части слов (partial: остальные слова не распознаны, смотреть глазами).
Подходит нескольким породам — None: лучше ничего, чем чужая порода.
Только стандартная библиотека; та же логика — в normalize.mjs, общие проверочные случаи — tests/normalize_*cases.json.
"""
import json
import pathlib
import re
import unicodedata

__all__ = ["canon", "normalize"]

_DATA = pathlib.Path(__file__).resolve().parent / "data" / "breeds.json"
_LOOKALIKE = str.maketrans("aceopxykmt", "асеорхукмт")       # латинские двойники внутри кириллического слова
_SPECIES_WORDS = {"кошка", "кошки", "кот", "собака", "собаки", "пес", "cat", "dog"}
_ANY = ("mix", "unknown")                                     # служебные записи подходят любому виду
_MIX_WORDS = set("метис метиска метисы помесь помеси беспородная беспородный беспородное дворняга дворняги дворняжка микс полукровка "
                 "mix mixed cross crossbreed crossbred mongrel mutt".split())  # одно такое слово в строке — уже не чистая порода
_RARE = {"extinct", "experimental", "unrecognized"}           # такие записи находятся только по своему полному названию
_default = None
_indexes = []                                                 # [(набор, индекс)] — сам набор, а не id(): адрес удалённого словаря достаётся новому


def canon(text):
    """Каноническая форма: NFKC, строчные, ё→е, латинские двойники в кириллических словах, знаки → пробел."""
    s = unicodedata.normalize("NFKC", str(text if text is not None else "")).lower().replace("ё", "е")
    words = re.sub(r"[^\w]+|_", " ", s, flags=re.UNICODE).split()
    return " ".join(w.translate(_LOOKALIKE) if re.search("[а-я]", w) else w for w in words)


def _strip(c):
    return " ".join(w for w in c.split() if w not in _SPECIES_WORDS)


def _index(data):
    for d, idx in _indexes:
        if d is data:
            return idx
    by_id = {b["id"]: b for b in data["breeds"]}
    spell = {}  # canon → [(id, how)]
    for b in data["breeds"]:
        target = b
        if b.get("deprecated"):
            target = by_id.get(b.get("replaced_by"))
            if target is None:
                continue
        for how, names in (("exact", [b.get("name_ru"), b.get("name_en"), b.get("name_orig")]), ("alias", (b.get("aliases_ru") or []) + (b.get("aliases_en") or []))):
            for n in names:
                c = canon(n)
                # «кошка», «dog» снимаются только у собак и кошек: у «Cat snake» и «Raccoon dog» это часть названия
                for k in ({c, _strip(c)} if target["species"] in ("dog", "cat") else {c}):
                    if k and (target["id"], how) not in spell.setdefault(k, []) and not any(i == target["id"] for i, _ in spell[k]):
                        spell[k].append((target["id"], how))
    glued = {}                                            # «буль терьер» = «бультерьер»: те же буквы без пробелов
    for k, lst in spell.items():
        glued.setdefault(k.replace(" ", ""), []).extend(lst)
    # опечатка и часть слов ищутся среди обычных пород: вымершая однофамилица не должна ни находиться по ошибке, ни мешать
    common = {k: c for k, c in ((k, [h for h in lst if by_id[h[0]].get("status") not in _RARE]) for k, lst in spell.items()) if c}
    idx = {"by_id": by_id, "spell": spell, "glued": glued, "tokens": [(frozenset(k.split()), k) for k in spell],
           "common": common, "common_tokens": [(frozenset(k.split()), k) for k in common]}
    _indexes.append((data, idx))
    del _indexes[:-4]
    return idx


def _fits(rec, species):
    return species is None or rec["species"] == species or rec["kind"] in _ANY


def _one(idx, hits, species):
    """Из совпавших (id, how) — единственная запись нужного вида. Ничью решает смысл: порода уточняет свою группу
    («амстафф-терьер»), разновидность — свою породу, «домашняя крыса» — крыса, а не беспородная."""
    best = {}
    for i, how in hits:
        if _fits(idx["by_id"][i], species) and (i not in best or how == "exact"):
            best[i] = how
    ids = set(best)
    if len(ids) > 1:
        recs = [idx["by_id"][i] for i in ids]
        parents = {r.get("parent") for r in recs}
        ids = {r["id"] for r in recs if r["id"] not in parents and not ids & set(r.get("members") or [])} or ids
        ids = {i for i in ids if idx["by_id"][i]["kind"] != "mix"} or ids
    if len(ids) != 1:
        return None
    i = next(iter(ids))
    return i, best[i]


def _dl(a, b, limit):
    """Расстояние Дамерау — Левенштейна (с перестановкой соседних букв); больше limit — возвращает limit + 1."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if prev2 is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        if min(cur) > limit:
            return limit + 1
        prev2, prev = prev, cur
    return prev[len(b)]


def _limit(n):
    return 0 if n < 5 else 1 if n <= 8 else 2


def _words_close(a, b):
    """Слов поровну — опечатка должна быть мелкой в каждом слове: «озёрный терьер» — не «чёрный терьер»."""
    a, b = a.split(), b.split()
    return len(a) != len(b) or all(_dl(x, y, 2) <= max(1, _limit(len(x))) for x, y in zip(a, b))


def _coatless(rec):
    """«Munchkin Longhair» → munchkin; у балинеза из «Siamese Longhair» → siamese: длина шерсти породу не меняет."""
    return {re.sub(r" (longhair|shorthair)$", "", canon(n)) for n in [rec.get("name_en")] + (rec.get("aliases_en") or []) if n}


def _kin(idx, a, b):
    """Одна порода, её разновидность, та же порода с другой шерстью или группа, в которую она входит: в одной строке они не спорят."""
    a, b = idx["by_id"][a], idx["by_id"][b]
    return a is b or bool(_coatless(a) & _coatless(b)) or a.get("parent") == b["id"] or b.get("parent") == a["id"] or b["id"] in (a.get("members") or []) or a["id"] in (b.get("members") or [])


def _partial(idx, q, species):
    """Порода по части слов: самое длинное написание набора, все слова которого есть в строке. None — если так подходит и другая порода:
    «бельгийский мастиф» (мастифов много), «немецкая овчарка + хаски» (пород две)."""
    best_n, keys = 0, []
    for toks, k in idx["common_tokens"]:
        if toks <= q and len(toks) >= best_n and any(_fits(idx["by_id"][i], species) for i, _ in idx["common"][k]):
            if len(toks) > best_n:
                best_n, keys = len(toks), []
            keys.append((toks, k))
    hit = _one(idx, [h for _, k in keys for h in idx["common"][k]], species)
    if not hit or idx["by_id"][hit[0]]["kind"] in ("group", "mix"):
        return hit and hit[0]
    used = [t for t, k in keys if any(i == hit[0] for i, _ in idx["common"][k])]
    rest = q - frozenset().union(*used)
    kids = set()
    for toks, k in idx["common_tokens"]:
        if toks <= rest or any(t < toks for t in used):
            for i, _ in idx["common"][k]:
                r = idx["by_id"][i]
                if _fits(r, species) and r["kind"] in ("breed", "variety", "designer") and not _kin(idx, hit[0], i):
                    return None
                if toks <= rest and r.get("parent") == hit[0]:
                    kids.add(i)                          # «бельгийская овчарка малинуа» — разновидность, а не порода целиком
    return kids.pop() if len(kids) == 1 else hit[0]


def normalize(text, species=None, data=None):
    """Написание → {'id', 'kind', 'how'} или None. how: exact | alias | tokens | fuzzy | partial | empty."""
    global _default
    if data is None:
        if _default is None:
            _default = json.loads(_DATA.read_text(encoding="utf-8"))
        data = _default
    idx = _index(data)

    def out(i, how):
        return {"id": i, "kind": idx["by_id"][i]["kind"], "how": how}

    c = canon(text)
    if not c or c.isdigit():
        return out("unknown", "empty") if "unknown" in idx["by_id"] else None
    variants = [c] + ([_strip(c)] if _strip(c) and _strip(c) != c else [])
    for v in variants:                                   # 1–2. точное название, народное написание
        hit = _one(idx, idx["spell"].get(v, []), species)
        if hit:
            return out(*hit)
        if any(_fits(idx["by_id"][i], species) for i, _ in idx["spell"].get(v, [])):
            return None                                   # совпало с несколькими породами — не гадаем
    v = variants[-1]
    q = frozenset(v.split())
    if q & _MIX_WORDS:                                   # 3. «метис немецкая овчарка», «Labrador mix» — помесь, а не порода
        mix = next((i for i, b in idx["by_id"].items() if b["kind"] == "mix"), None)
        return out(mix, "tokens") if mix else None
    same = [h for toks, k in idx["tokens"] if toks == q for h in idx["spell"][k]]
    hit = _one(idx, idx["glued"].get(v.replace(" ", ""), []), species) or _one(idx, same, species)
    if hit:                                              # 4. те же слова слитно или в другом порядке
        return out(hit[0], "tokens")
    # 5. опечатка: одна буква для 5–8 знаков, две — от 9. Раньше, чем часть слов: «французкий бульдог» — не просто «бульдог»
    limit = _limit(len(v))
    if limit:
        best_d, found = limit + 1, set()
        for k, lst in idx["common"].items():
            d = _dl(v, k, min(limit, best_d))
            if d <= limit and d <= best_d and _words_close(v, k):
                ids = {i for i, _ in lst if _fits(idx["by_id"][i], species)}
                if not ids:
                    continue
                if d < best_d:
                    best_d, found = d, set()
                found |= ids
        if len(found) == 1:
            return out(next(iter(found)), "fuzzy")
    i = _partial(idx, q, species)                        # 6. порода по части слов
    return out(i, "partial") if i else None
