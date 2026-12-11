# -*- coding: utf-8 -*-
"""pet-breed-crosswalk: любое написание породы → запись набора.

    from normalize import normalize
    normalize("йорк", "dog")            # {'id': 'dog-yorkshire-terrier', 'kind': 'breed', 'how': 'alias'}
    normalize("Абиссинская")            # None — без вида неоднозначно (кошка и морская свинка)
    normalize("Абиссинская", "cat")     # {'id': 'cat-abyssinian', ...}

Порядок: точное название → народное написание → те же слова в другом порядке или с лишними словами →
опечатка в одну-две буквы. Совпало с записями разных пород — None (лучше ничего, чем догадка).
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
_cache = {}


def canon(text):
    """Каноническая форма: NFKC, строчные, ё→е, латинские двойники в кириллических словах, знаки → пробел."""
    s = unicodedata.normalize("NFKC", str(text if text is not None else "")).lower().replace("ё", "е")
    words = re.sub(r"[^\w]+|_", " ", s, flags=re.UNICODE).split()
    return " ".join(w.translate(_LOOKALIKE) if re.search("[а-я]", w) else w for w in words)


def _strip(c):
    return " ".join(w for w in c.split() if w not in _SPECIES_WORDS)


def _index(data):
    key = id(data)
    if key in _cache:
        return _cache[key]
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
                for k in {c, _strip(c)}:
                    if k and (target["id"], how) not in spell.setdefault(k, []) and not any(i == target["id"] for i, _ in spell[k]):
                        spell[k].append((target["id"], how))
    glued = {}                                            # «буль терьер» = «бультерьер»: те же буквы без пробелов
    for k, lst in spell.items():
        glued.setdefault(k.replace(" ", ""), []).extend(lst)
    idx = {"by_id": by_id, "spell": spell, "glued": glued, "tokens": [(frozenset(k.split()), k) for k in spell]}
    _cache[key] = idx
    return idx


def _fits(rec, species):
    return species is None or rec["species"] == species or rec["kind"] in _ANY


def _one(idx, hits, species):
    """Из совпавших (id, how) — единственная запись нужного вида. Ничью решает смысл: порода уточняет свою группу
    («амстафф-терьер»), разновидность — свою породу, «метис» главнее породы («метис такса»)."""
    best = {}
    for i, how in hits:
        if _fits(idx["by_id"][i], species) and (i not in best or how == "exact"):
            best[i] = how
    ids = set(best)
    if len(ids) > 1:
        recs = [idx["by_id"][i] for i in ids]
        parents = {r.get("parent") for r in recs}
        ids = {r["id"] for r in recs if r["id"] not in parents and not ids & set(r.get("members") or [])} or ids
        ids = {r["id"] for r in recs if r["kind"] == "mix"} or ids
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


def normalize(text, species=None, data=None):
    """Написание → {'id', 'kind', 'how'} или None. how: exact | alias | tokens | fuzzy | empty."""
    if data is None:
        if "default" not in _cache:
            _cache["default"] = json.loads(_DATA.read_text(encoding="utf-8"))
        data = _cache["default"]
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
    hit = _one(idx, idx["glued"].get(variants[-1].replace(" ", ""), []), species)
    if hit:
        return out(hit[0], "tokens")
    q = frozenset(variants[-1].split())                  # 3. те же слова в другом порядке или с лишними словами
    best_n, hits = 0, []
    for toks, k in idx["tokens"]:
        if toks <= q and len(toks) >= best_n:
            fit = [(i, how) for i, how in idx["spell"][k] if _fits(idx["by_id"][i], species)]
            if not fit:
                continue
            if len(toks) > best_n:
                best_n, hits = len(toks), []
            hits += fit
    group = None
    if hits:
        hit = _one(idx, hits, species)
        if not hit or idx["by_id"][hit[0]]["kind"] != "group":
            return out(hit[0], "tokens") if hit else None
        group = out(hit[0], "tokens")                    # «ёркширский терьер»: сначала опечатка, потом общее слово «терьер»
    v = variants[-1]                                     # 4. опечатка: одна буква для 5–8 знаков, две — от 9
    limit = _limit(len(v))
    if limit:
        best_d, found = limit + 1, set()
        for k, lst in idx["spell"].items():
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
    return group
