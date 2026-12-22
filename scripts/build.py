#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build/*.json + curated/*.json → data/breeds.json, data/breeds.csv, data/aliases.csv.

    python3 scripts/build.py            # собрать и записать data/
    python3 scripts/build.py --report   # только отчёт и build/match_todo.json (что осталось на суждение)

Правила:
  • собаки — от официального списка FCI (id от английского названия FCI), русское название — РКФ по номеру FCI;
  • породы, признанные только РКФ, — отдельные записи; rkf.national — «признана РКФ, но не FCI», а не «российская»;
  • кошки — от таблицы WCF EMS Code; признание FIFe сверяется со списком самой FIFe;
  • Wikidata привязывается автоматически только при единственном совпадении названия; остальное — решения
    curated/match_decisions.json (каждое проверено вторым проходом);
  • однажды выданный id не исчезает: только deprecated + replaced_by.
"""
import csv
import datetime
import json
import pathlib
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from normalize import canon  # noqa: E402

BUILD, CUR, DATA = ROOT / "build", ROOT / "curated", ROOT / "data"
HEALTH = ROOT.parent / "breed-health-reference" / "data" / "breed-health.json"
VERSION = "2.1.0"
WD = "https://www.wikidata.org/wiki/"
# списки, которые сверялись вручную: решения registry и rkf в curated/match_decisions.json
TICA = "https://web.archive.org/web/20241106103829/https://tica.org/wp-content/uploads/2024/08/Standing-Rules-Version-C-13-June-2024.pdf"
RKF_LIST = "https://help.rkf.online/ru/knowledge_base/art/611/cat/487/prilozenie--1-nomenklatura-porod-priznannih-fci-i-rkf-s-klassifikaciej-po-razmeram"
SMALL = {"of", "de", "du", "da", "do", "del", "della", "dell", "di", "and", "et", "the", "a", "von", "van", "des", "la", "le"}
ELISION = {"l", "d", "dell"}
# Цветовые «разновидности» FCI записями не становятся: окрас породу не уточняет.
COLOUR = re.compile(r"\b(black|white|brown|fawn|brindle[d]?|tan|red|blue|liver|ash|grey|silver|apricot|ruby|blenheim|tricolour|"
                    r"parti-?colours?|self coloured|solid|colours?|blond|gold|orange|roan|pied|pepper|pearl|merle|chestnut)\b", re.I)
GENERIC = {"standard", "miniature", "toy", "medium", "size", "sized", "large", "small", "great", "giant", "intermediate", "dwarf",
           "smooth", "haired", "long", "longhaired", "short", "rough", "wire", "hairless", "powder", "puff", "double", "coat",
           "fringed", "and", "wavy", "shorter", "curly", "harsh", "outer"}
RKF_ABBR = {"к-ш": "короткошёрстная", "ж-ш": "жесткошёрстная"}
RKF_QUALIFIER = {"гладкошерстный", "черно-подпалый"}  # в скобках у РКФ — уточнение породы, а не второе название
FIELDS = ["id", "kind", "species", "name_ru", "name_en", "name_orig", "parent", "members", "parents", "fci", "rkf", "cat_registries",
          "status", "clubs", "country", "wikidata", "vbo", "latin", "health_ref", "aliases_ru", "aliases_en", "sources", "deprecated",
          "replaced_by"]
NOT_BREED = {"group", "species", "mix", "unknown"}  # у этих записей статуса признания нет


def slug(name):
    name = re.sub(r"(?<=\w)['’]s\b", "s", (name or "").replace("&", " and "))  # «Aphrodite's» → aphrodites, «Black & Tan» → black-and-tan
    s = unicodedata.normalize("NFKD", name).replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("ß", "ss")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def title(upper):
    """Название FCI ПРОПИСНЫМИ → обычная запись: «IRISH GLEN OF IMAAL TERRIER» → «Irish Glen of Imaal Terrier»."""
    def word(m):
        w = m.group(0)
        head, _, tail = w.partition("'")
        if tail and head.lower() in ELISION:  # «L'ARIÈGE» → «l'Ariège»
            return (head.capitalize() if m.start() == 0 else head.lower()) + "'" + tail.capitalize()
        return w.lower() if w.lower() in SMALL and m.start() > 0 else w[:1].upper() + w[1:].lower()
    s = re.sub(r"(?<=\w)- (?=\w)", "-", re.sub(r"&(?=\S)", "& ", upper or ""))  # «SHORT- HAIRED» — перенос вёрстки FCI
    return re.sub(r"[^\W\d_]+(?:'[^\W\d_]+)?", word, re.sub(r"\s+", " ", s).strip())


def variety_name(breed, raw):
    """Имя разновидности: самостоятельное («Pomeranian») — как есть; общее слово («Standard») — «Порода (Standard)»."""
    raw = re.sub(r"\)\s*$", "", raw.strip()) if raw.count("(") < raw.count(")") else raw.strip()
    raw = re.sub(r"\s+-\s+with\b.*$", "", raw)
    alias = [a.strip() for a in re.findall(r"\(([^)]+)\)", raw)]
    name = re.sub(r"\s*\([^)]*\)", "", raw).strip()
    if name.isupper():
        name = title(name)
    words = set(canon(name).split())
    if words and words <= GENERIC:
        return "%s (%s)" % (breed, name), alias
    return name, alias


def cat_name(raw):
    """«Highland Fold (Scottish Fold Longhair)» → («Highland Fold», [«Scottish Fold Longhair»])."""
    alias = [a.strip() for a in re.findall(r"\(([^)]+)\)", raw)]
    parts = [p.strip() for p in re.sub(r"\s*\([^)]*\)", "", raw).split("/") if p.strip()]
    alias = parts[1:] + [x.strip() for a in alias for x in a.split("/") if x.strip()]
    return parts[0], alias


def lost_ids(old, new):
    have = {b["id"] for b in new}
    return sorted(b["id"] for b in old if b["id"] not in have)


def _load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _keys(*names):
    """Канонические формы названий (и без слов «dog / собака / cat / кошка») для сопоставления."""
    out = set()
    for n in names:
        c = canon(n)
        if not c:
            continue
        out.add(c)
        c2 = re.sub(r"\b(dog|cat|собака|кошка)\b", " ", c)
        c2 = re.sub(r"\s+", " ", c2).strip()
        if c2:
            out.add(c2)
    return out


def _wd_index(items, ru=True):
    idx = {}
    for w in items:
        names = [w["label_en"], w["enwiki_title"]] + w["aliases_en"]
        if ru:
            names += [w["label_ru"], w["ruwiki_title"]] + w["aliases_ru"]
        for k in _keys(*names):
            idx.setdefault(k, set()).add(w["qid"])
    return idx


def _rec(**kw):
    r = {"id": None, "kind": "breed", "species": None, "name_ru": None, "name_en": None, "name_orig": None, "parent": None,
         "members": [], "parents": [], "fci": None, "rkf": None, "cat_registries": None, "status": None, "clubs": {}, "country": None,
         "wikidata": None, "vbo": None, "latin": None, "health_ref": None, "aliases_ru": [], "aliases_en": [], "sources": {}, "deprecated": False, "replaced_by": None}
    r.update(kw)
    return r


def status_of(rec):
    """recognized — породу ведёт FCI, РКФ, кошачий реестр или клуб (в том числе предварительно); designer — unrecognized;
    группа, вид, метис — без статуса. Явно заданный статус (extinct, experimental) не перебивается."""
    if rec.get("status"):
        return rec["status"]
    if rec["kind"] in NOT_BREED:
        return None
    if rec["kind"] == "designer":
        return "unrecognized"
    if rec["fci"] or rec["rkf"] or rec["clubs"] or any((rec["cat_registries"] or {}).values()):
        return "recognized"
    return None


def apply_additions(recs, add, todo):
    """curated/additions.json: records — новые записи целиком (с источниками), updates — дополнения к выданным:
    клубы, написания с источником, Wikidata, латынь, VBO. Новая запись не может занять выданный id."""
    by = {r["id"]: r for r in recs}
    for s in add.get("records", []):
        if s["id"] in by:
            raise SystemExit("additions: id %s уже выдан" % s["id"])
        r = _rec(**{k: v for k, v in s.items() if k != "note"})
        for lang in ("aliases_en", "aliases_ru"):
            r[lang] = [a["alias"] if isinstance(a, dict) else a for a in r[lang]]
        recs.append(r)
        by[r["id"]] = r
    for u in add.get("updates", []):
        r = by.get(u["id"])
        if r is None:
            todo.append({"type": "update-unknown-id", "update": u})
            continue
        r["clubs"] = {**r["clubs"], **u.get("clubs", {})}
        if u.get("deprecated"):  # запись переехала (другой вид, склейка): номер остаётся и ведёт на новый
            r["deprecated"], r["replaced_by"] = True, u.get("replaced_by")
        for f in ("wikidata", "latin", "vbo", "status", "name_ru", "country", "parent"):
            if u.get(f) and (not r.get(f) or f in u.get("replace", ())):  # replace — исправление ошибки, с новым источником
                r[f] = u[f]
                if (u.get("sources") or {}).get(f):
                    r["sources"][f] = u["sources"][f]
        for lang in ("en", "ru"):
            gone = {canon(a) for a in u.get("remove_aliases_" + lang, [])}  # написание переехало к более точной записи
            r["aliases_" + lang] = [a for a in r["aliases_" + lang] if canon(a) not in gone]
            for a in u.get("aliases_" + lang, []):
                r["aliases_" + lang].append(a["alias"] if isinstance(a, dict) else a)
    return recs


def _attach_wd(rec, w, name_ru_ok=True):
    """Привязывает элемент Wikidata; возвращает поля, которые заполнил из него (чтобы их можно было снять)."""
    rec["wikidata"] = w["qid"]
    rec["sources"]["wikidata"] = WD + w["qid"]
    filled = []
    if name_ru_ok and not rec["name_ru"]:
        if w["ruwiki_title"]:
            rec["name_ru"], rec["sources"]["name_ru"] = w["ruwiki_title"], w["ruwiki_url"]
        elif w["label_ru"]:
            rec["name_ru"], rec["sources"]["name_ru"] = w["label_ru"], WD + w["qid"]
        if rec["name_ru"]:
            filled.append("name_ru")
    if not rec["country"] and w["country"] and not rec["fci"] and rec["kind"] != "group":  # у FCI пусто — значит, регион или две страны: Wikidata не перебивает
        rec["country"], rec["sources"]["country"] = w["country"], WD + w["qid"]
        filled.append("country")
    return filled


def build(extra_decisions=()):
    fci = _load(BUILD / "fci.json", None)
    rkf = _load(BUILD / "rkf.json", None)
    wd = _load(BUILD / "wikidata.json", None)
    cats = _load(BUILD / "cats.json", None)
    dec = _load(CUR / "match_decisions.json", []) + list(extra_decisions)
    special = _load(CUR / "special.json", {"records": [], "wcf_overrides": {}})
    aliases = _load(CUR / "aliases.json", [])
    wd_by = {w["qid"]: w for w in wd["items"]}
    d_fci = {d["fci"]: d for d in dec if d.get("type") == "fci-wd"}
    d_rkf = {d["rkf"]: d for d in dec if d.get("type") == "rkf-wd"}
    d_wcf = {d["ems"]: d for d in dec if d.get("type") == "wcf-wd"}
    d_fife = {d["fife"]: d for d in dec if d.get("type") == "fife-wcf"}
    d_extra = [d for d in dec if d.get("type") == "wd-extra"]
    d_cfa = {d["cfa"]: d for d in dec if d.get("type") == "cfa"}
    d_health = {d["health"]: d for d in dec if d.get("type") == "health"}
    recs, todo, used, pending, auto = [], [], {}, [], {}

    def claim(rec, qid, why):
        """QID достаётся одной записи; второй претендент уходит на суждение."""
        if qid in used:
            todo.append({"type": "conflict", "wikidata": qid, "records": [used[qid], rec["id"]], "why": why})
            return False
        used[qid] = rec["id"]
        return True

    # ── собаки: FCI ────────────────────────────────────────────────────────────────────────────────────
    dogs = [w for w in wd["items"] if w["species"] == "dog"]
    idx = _wd_index(dogs)
    idx_en = _wd_index(dogs, ru=False)
    rk = {b["fci_number"]: b for b in rkf["breeds"] if b["fci_number"]}
    for b in sorted(fci["breeds"], key=lambda x: x["number"]):
        en_parts = [p.strip() for p in b["name_en"].split(",")]
        name_en = title(en_parts[0])
        rec = _rec(id="dog-" + slug(name_en), species="dog", name_en=name_en, name_orig=title(b["name_orig"]) if b["name_orig"] else None,
                   fci={"number": b["number"], "group": b["group"], "section": b["section"], "status": b["status"]},
                   country=b["country"], aliases_en=[title(p) for p in en_parts[1:]])
        rec["sources"].update(fci=b["url"], name_en=b["url"])
        if rec["name_orig"]:
            rec["sources"]["name_orig"] = b["url"]
        if b["country"]:
            rec["sources"]["country"] = b["url"]
        r = rk.get(b["number"])
        if r:
            ru = " ".join(RKF_ABBR.get(w, w) for w in r["name_ru"].split())
            qual = [a for a in r["alt_ru"] if a in RKF_QUALIFIER]  # «Фокстерьер (гладкошерстный)»: скобка — часть названия
            if qual:
                ru += " (%s)" % qual[0]
            rec.update(name_ru=ru, rkf={"listed": True, "national": False}, aliases_ru=[a for a in r["alt_ru"] if a not in RKF_QUALIFIER]
                       + ([r["name_ru"]] if any(w in RKF_ABBR for w in r["name_ru"].split()) else []))
            rec["sources"].update(name_ru=r["url"], rkf=r["url"])
        d = d_fci.get(b["number"])
        if d:
            if d.get("wikidata") and d["wikidata"] in wd_by and claim(rec, d["wikidata"], "decision"):
                _attach_wd(rec, wd_by[d["wikidata"]])
        else:
            q = set()
            for k in _keys(b["name_en"], b["name_orig"], *en_parts, *( [r["name_ru"]] + r["alt_ru"] if r else [])):
                q |= idx.get(k, set())
            if len(q) == 1:
                pending.append((rec, next(iter(q)), True))
            else:
                todo.append({"type": "fci-wd", "fci": b["number"], "name_en": name_en, "name_orig": rec["name_orig"], "name_ru": rec["name_ru"],
                             "candidates": sorted(q)})
        recs.append(rec)
        for v in b["varieties"]:
            if COLOUR.search(v["name"]):
                continue
            vname, valias = variety_name(name_en, v["name"])
            vid = rec["id"] + "-" + slug(re.sub(r"^%s \((.*)\)$" % re.escape(name_en), r"\1", vname))
            vr = _rec(id=vid, kind="variety", species="dog", name_en=vname, parent=rec["id"], aliases_en=valias,
                      fci=dict(rec["fci"]), country=rec["country"])
            vr["sources"].update(fci=b["url"], name_en=b["url"])
            if rec["country"]:
                vr["sources"]["country"] = b["url"]
            q = set()
            for k in _keys(vname, *valias):
                q |= idx_en.get(k, set())
            if len(q) == 1:
                pending.append((vr, next(iter(q)), True))
            recs.append(vr)

    # ── собаки: породы, признанные только РКФ ───────────────────────────────────────────────────────────
    for r in rkf["breeds"]:
        if not r["national"]:
            continue
        d = d_rkf.get(r["name_ru"]) or {}
        q = set()
        for k in _keys(r["name_ru"], *r["alt_ru"]):
            q |= idx.get(k, set())
        qid = d.get("wikidata") if d else (next(iter(q)) if len(q) == 1 else None)
        w = wd_by.get(qid) if qid else None
        name_en = d.get("name_en") or (w["label_en"] if w and w["label_en"] else None)
        rec = _rec(id=None, species="dog", name_ru=r["name_ru"], name_en=name_en, aliases_ru=list(r["alt_ru"]),
                   rkf={"listed": True, "national": True})
        rec["sources"].update(name_ru=r["url"], rkf=r["url"])
        if r.get("country"):
            rec["country"], rec["sources"]["country"] = r["country"], r["url"]
        if name_en:
            rec["sources"]["name_en"] = d.get("name_en_source") or (WD + qid)
        rec["id"] = d.get("id") or ("dog-" + slug(name_en) if name_en else None)
        if rec["id"] is None:
            todo.append({"type": "rkf-wd", "rkf": r["name_ru"], "alt_ru": r["alt_ru"], "candidates": sorted(q)})
            continue
        if w is not None and d:
            if claim(rec, qid, "decision"):
                _attach_wd(rec, w, name_ru_ok=False)
        elif w is not None:
            pending.append((rec, qid, False))
        elif not d:
            todo.append({"type": "rkf-wd", "rkf": r["name_ru"], "alt_ru": r["alt_ru"], "candidates": sorted(q)})
        recs.append(rec)

    # ── кошки: таблица WCF + список FIFe ────────────────────────────────────────────────────────────────
    catw = [w for w in wd["items"] if w["species"] == "cat"]
    cidx = _wd_index(catw, ru=False)
    wcf_url, fife_url = cats["sources"]["wcf"], cats["sources"]["fife"]
    by_ems = {}
    seen_names = {}
    for row in cats["wcf"]:
        seen_names[cat_name(row["name_en"])[0]] = seen_names.get(cat_name(row["name_en"])[0], 0) + 1
    for row in cats["wcf"]:
        ov = special.get("wcf_overrides", {}).get(row["ems"], {})
        if ov.get("skip"):
            continue
        name, alias = cat_name(row["name_en"])
        if seen_names[name] > 1:  # одно название в двух категориях WCF — уточняем длиной шерсти
            name += " Shorthair" if row["category"] == "SHORTHAIR" else " Longhair"
        name = ov.get("name_en", name)
        alias = ov.get("aliases_en", alias)
        rec = _rec(id=ov.get("id") or "cat-" + slug(re.sub(r"\s+Cat$", "", name)), species="cat", name_en=name, aliases_en=alias,
                   cat_registries={**row["registries"], "tica": row["registries"]["tica"] or None, "cfa": False}, kind=ov.get("kind", "breed"), parent=ov.get("parent"))
        rec["sources"].update(name_en=wcf_url, cat_registries=wcf_url)
        # прочие организации из той же строки таблицы WCF («ALL» — все сразу, конкретных клубов не называет)
        rec["clubs"] = {b: wcf_url for b in row.get("recognized_by", []) if b not in ("WCF", "FIFE", "TICA", "CFA", "ALL")}
        d = d_wcf.get(row["ems"])
        if d:
            if d.get("wikidata") and d["wikidata"] in wd_by and claim(rec, d["wikidata"], "decision"):
                _attach_wd(rec, wd_by[d["wikidata"]])
        else:
            q = set()
            for k in _keys(name, *alias):
                q |= cidx.get(k, set())
            if len(q) == 1:
                pending.append((rec, next(iter(q)), True))
            else:
                todo.append({"type": "wcf-wd", "ems": row["ems"], "name_en": row["name_en"], "candidates": sorted(q)})
        by_ems[row["ems"]] = rec
        recs.append(rec)
    names = {}
    for ems, rec in by_ems.items():
        for k in _keys(rec["name_en"], *rec["aliases_en"]):
            names.setdefault(k, set()).add(ems)
    for code, fname in sorted(cats["fife"].items()):
        d = d_fife.get(code)
        if d:
            target = d.get("ems")
        else:
            q = set()
            for k in _keys(fname, fname.replace("Kurilean", "Kurilian"), re.sub(r"\s+Shorthair$", "", fname)):
                q |= names.get(k, set())
            target = next(iter(q)) if len(q) == 1 else None
            if target is None:
                todo.append({"type": "fife-wcf", "fife": code, "name_en": fname, "candidates": sorted(q)})
                continue
        if target and target in by_ems:
            rec = by_ems[target]
            rec["cat_registries"]["fife"] = True
            rec["sources"]["cat_registries"] = wcf_url + " ; " + fife_url
    for rec in by_ems.values():
        rec["sources"]["cat_registries"] += " ; " + cats["sources"]["cfa"]
    cat_by = {r["id"]: r for r in by_ems.values()}
    for key, url in sorted(cats["cfa"].items()):  # признание CFA — по её списку пород; какие это записи — решение
        ids = d_cfa.get(key, {}).get("ids") or []
        if not ids or any(i not in cat_by for i in ids):
            todo.append({"type": "cfa", "cfa": key, "ids": ids})
        for i in ids:
            if i in cat_by:
                cat_by[i]["cat_registries"]["cfa"] = True
                cat_by[i]["sources"]["cat_registries"] = cat_by[i]["sources"]["cat_registries"].replace(cats["sources"]["cfa"], url)

    # автоматические привязки: QID достаётся записи, только если на него претендует она одна
    # («Welsh Corgi» подходит и пемброку, и кардигану — значит, никому; такие уходят на суждение)
    claims = {}
    for rec, qid, _ in pending:
        claims.setdefault(qid, []).append(rec["id"])
    for rec, qid, ru_ok in pending:
        if len(claims[qid]) == 1 and qid not in used:
            used[qid] = rec["id"]
            auto[rec["id"]] = _attach_wd(rec, wd_by[qid], name_ru_ok=ru_ok)
    for qid, ids in sorted(claims.items()):
        if len(ids) > 1 and qid not in used:  # QID, уже отданный решением, — не спор
            todo.append({"type": "conflict", "wikidata": qid, "label": wd_by[qid]["label_en"], "records": sorted(set(ids))})

    # ── записи, заведённые руками, и дополнительные породы Wikidata по решениям ────────────────────────────
    for d in d_extra:
        w = wd_by.get(d["wikidata"])
        if not w or d.get("decision") != "breed" or d["wikidata"] in used:
            continue
        name_en = d.get("name_en") or w["label_en"]
        rec = _rec(id=d.get("id") or "%s-%s" % (w["species"], slug(name_en)), species=w["species"], name_en=name_en)
        rec["sources"]["name_en"] = WD + w["qid"]
        if claim(rec, w["qid"], "extra"):
            _attach_wd(rec, w)
            recs.append(rec)
    for s in special.get("records", []):
        recs.append(_rec(**s))
    additions = _load(CUR / "additions.json", {})
    apply_additions(recs, additions, todo)  # версия 1.1: клубы, новые породы и виды
    by_id = {r["id"]: r for r in recs}
    for d in d_extra:  # элемент Wikidata — та же порода, что уже есть в наборе: QID достаётся этой записи
        r, w = by_id.get(d.get("same_as")), wd_by.get(d["wikidata"])
        if d.get("decision") != "same" or r is None or w is None or d["wikidata"] in used:
            continue
        if r["wikidata"]:
            if r["id"] not in auto:  # QID записи пришёл из решения — второе решение его не перебивает
                todo.append({"type": "conflict", "wikidata": d["wikidata"], "records": [r["id"]], "why": "same: у записи уже есть QID по решению"})
                continue
            used.pop(r["wikidata"], None)  # автоматический подбор по названию уступает проверенному решению
            for f in auto.pop(r["id"]):
                r[f] = None
                r["sources"].pop(f, None)
        used[d["wikidata"]] = r["id"]
        _attach_wd(r, w)
    for d in dec:  # русское название по решению (с источником) главнее автоматического
        if d.get("type") == "name-ru" and d.get("id") in by_id and d.get("name_ru") and d.get("source"):
            by_id[d["id"]]["name_ru"] = d["name_ru"]
            by_id[d["id"]]["sources"]["name_ru"] = d["source"]
        elif d.get("type") == "country" and d.get("id") in by_id:  # источники расходятся → None; ошибка Wikidata → верная страна с источником
            r = by_id[d["id"]]
            r["country"] = d["country"]
            r["sources"].pop("country", None)
            if d["country"]:
                r["sources"]["country"] = d["source"]
        elif d.get("type") == "registry" and d.get("id") in by_id:
            r = by_id[d["id"]]
            r["cat_registries"] = r["cat_registries"] or {"wcf": None, "fife": None, "tica": None, "cfa": None}
            r["cat_registries"][d["registry"]] = d["value"]
            if d.get("source") and d["source"] not in r["sources"].get("cat_registries", ""):
                r["sources"]["cat_registries"] = " ; ".join(x for x in (r["sources"].get("cat_registries"), d["source"]) if x)
        elif d.get("type") == "rkf" and d.get("id") in by_id:  # порода есть в номенклатуре РКФ, а страницы стандарта нет
            by_id[d["id"]]["rkf"] = {"listed": d["listed"], "national": d["national"]}
            by_id[d["id"]]["sources"]["rkf"] = d["source"]

    # ── народные написания, ссылка на breed-health-reference ────────────────────────────────────────────
    by_id = {r["id"]: r for r in recs}
    for a in aliases:
        r = by_id.get(a["id"])
        if r is None:
            todo.append({"type": "alias-unknown-id", "alias": a})
            continue
        key = "aliases_ru" if a["lang"] == "ru" else "aliases_en"
        if canon(a["alias"]) not in {canon(x) for x in [r["name_ru"], r["name_en"]] + r[key] if x}:
            r[key].append(a["alias"])
    for u in additions.get("updates", []):  # написания из curated/aliases.json, переехавшие к более точной записи
        r = by_id.get(u["id"])
        for lang in ("en", "ru") if r else ():
            gone = {canon(a) for a in u.get("remove_aliases_" + lang, [])}
            r["aliases_" + lang] = [a for a in r["aliases_" + lang] if canon(a) not in gone]
    # «Munchkin Longhair» без русского названия всё равно ищут по-русски: «манчкин длинношёрстный» — от названия короткошёрстной записи
    short = {r["name_en"]: r for r in recs if r["species"] == "cat" and r["kind"] == "breed" and r["name_ru"]}
    for r in short.values():  # «Oriental Shorthair» — «Ориентальная кошка»: шерсть есть только в английском названии
        ru = re.sub(r"\s+кошка$", "", r["name_ru"])
        if r["name_en"].endswith(" Shorthair") and ru != r["name_ru"] and "короткош" not in ru:
            r["aliases_ru"].append(ru + " короткошёрстная")
    for r in recs:
        for n in [r["name_en"]] + r["aliases_en"] if r["species"] == "cat" and r["kind"] == "breed" else []:
            base = n[:-9] if n.endswith(" Longhair") else None
            s = short.get(base) or short.get("%s Shorthair" % base)
            if s and s is not r:
                ru = re.sub(r"\s+короткошёрстн(ая|ый)|\s+кошка$", "", s["name_ru"])
                r["aliases_ru"].append(ru + (" длинношёрстная" if ru.endswith("ая") else " длинношёрстный"))
    if HEALTH.exists():
        ru_idx = {}
        for r in recs:
            if r["kind"] in ("breed", "variety", "species"):
                for k in _keys(r["name_ru"], *r["aliases_ru"]):
                    ru_idx.setdefault((r["species"], k), set()).add(r["id"])
        refs = {}
        for h in json.loads(HEALTH.read_text(encoding="utf-8"))["breeds"]:
            name = h["breed_ru"].split(":")[0]  # «Жако (серый попугай): содержание, уход и здоровье»
            q = set()
            for k in _keys(name, re.sub(r"\s*\([^)]*\)", "", name)):
                q |= ru_idx.get((h["species"], k), set())
            if h["id"] in d_health:
                for i in d_health[h["id"]]["ids"]:
                    by_id[i]["health_ref"] = h["id"]
            elif len(q) == 1:
                refs.setdefault(next(iter(q)), set()).add(h["id"])
        for i, hs in refs.items():  # на запись претендуют две статьи («красноухая» и «сухопутная» черепаха) — ни одной
            if len(hs) == 1 and not by_id[i]["health_ref"]:
                by_id[i]["health_ref"] = hs.pop()

    for r in recs:
        r["status"] = status_of(r)
        r["aliases_ru"] = sorted(a for a in set(r["aliases_ru"]) if canon(a) != canon(r["name_ru"] or ""))
        r["aliases_en"] = sorted(set(r["aliases_en"]))
        r["sources"] = dict(sorted(r["sources"].items()))
    dup = sorted({r["id"] for r in recs if sum(1 for x in recs if x["id"] == r["id"]) > 1})
    if dup:
        raise SystemExit("одинаковый id у нескольких записей: %s" % ", ".join(dup))
    recs.sort(key=lambda r: r["id"])
    doc = {"meta": {"name": "pet-breed-crosswalk", "version": VERSION, "license": "CC-BY-4.0",
                    "generated": max(fci["fetched"], rkf["fetched"], wd["fetched"], cats["fetched"], "2026-12-22"),
                    "sources": [{"name": "FCI breeds nomenclature", "url": fci["source"], "fetched": fci["fetched"]},
                                {"name": "РКФ, стандарты пород", "url": rkf["source"], "fetched": rkf["fetched"]},
                                {"name": "Wikidata", "url": wd["source"], "fetched": wd["fetched"]},
                                {"name": "WCF EMS Code", "url": wcf_url, "fetched": cats["fetched"], "table_date": cats.get("wcf_table_date")},
                                {"name": "FIFe breeds", "url": fife_url, "fetched": cats["fetched"]},
                                {"name": "CFA breeds", "url": cats["sources"]["cfa"], "fetched": cats["fetched"]},
                                {"name": "TICA Standing Rules, 13 June 2024, 701.4", "url": TICA, "fetched": "2026-12-22"},
                                {"name": "РКФ, номенклатура пород (Приложение № 1 к Положению о племенной работе)", "url": RKF_LIST, "fetched": "2026-12-22"},
                                {"name": "breed-health-reference", "url": "https://github.com/Bio-Vet/breed-health-reference",
                                 "version": _load(HEALTH, {"meta": {}})["meta"].get("version")}]},
           "breeds": [{k: r[k] for k in FIELDS} for r in recs]}
    return doc, {"todo": todo}


def report(doc, rep):
    b = doc["breeds"]
    by = {}
    for r in b:
        by[(r["species"], r["kind"])] = by.get((r["species"], r["kind"]), 0) + 1
    print("записей %d: %s" % (len(b), ", ".join("%s/%s %d" % (k[0], k[1], v) for k, v in sorted(by.items()))))
    for sp in ("dog", "cat"):
        xs = [r for r in b if r["species"] == sp and r["kind"] in ("breed", "variety")]
        print("  %s: без русского названия %d, без Wikidata %d, со ссылкой на breed-health %d" % (
            sp, sum(not r["name_ru"] for r in xs), sum(not r["wikidata"] for r in xs), sum(bool(r["health_ref"]) for r in xs)))
    kinds = {}
    for t in rep["todo"]:
        kinds[t["type"]] = kinds.get(t["type"], 0) + 1
    print("  на суждение: %s" % (", ".join("%s %d" % kv for kv in sorted(kinds.items())) or "ничего"))


def write(doc):
    DATA.mkdir(exist_ok=True)
    old = _load(DATA / "breeds.json", {"breeds": []})["breeds"]
    lost = lost_ids(old, doc["breeds"])
    if lost and "--allow-lost" not in sys.argv:
        raise SystemExit("id исчезли без deprecated (id неизменяемы): %s" % ", ".join(lost[:20]))
    (DATA / "breeds.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(DATA / "breeds.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "kind", "species", "name_ru", "name_en", "parent", "fci_number", "fci_group", "fci_section", "fci_status",
                    "rkf_national", "wcf", "fife", "tica", "cfa", "country", "wikidata", "health_ref", "status", "clubs", "vbo", "latin"])
        for r in doc["breeds"]:
            f_, c = r["fci"] or {}, r["cat_registries"] or {}
            w.writerow([r["id"], r["kind"], r["species"], r["name_ru"] or "", r["name_en"] or "", r["parent"] or "",
                        f_.get("number", ""), f_.get("group", ""), f_.get("section") or "", f_.get("status", ""),
                        "" if not r["rkf"] else int(r["rkf"]["national"]),
                        *["" if c.get(k) is None else int(c[k]) for k in ("wcf", "fife", "tica", "cfa")],
                        r["country"] or "", r["wikidata"] or "", r["health_ref"] or "", r["status"] or "", ";".join(sorted(r["clubs"])),
                        r["vbo"] or "", r["latin"] or ""])
    with open(DATA / "aliases.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["spelling", "lang", "species", "id"])
        for r in doc["breeds"]:
            for lang, names in (("ru", [r["name_ru"]] + r["aliases_ru"]), ("en", [r["name_en"]] + r["aliases_en"])):
                for n in names:
                    if n:
                        w.writerow([n, lang, r["species"], r["id"]])


def main():
    doc, rep = build()
    report(doc, rep)
    BUILD.mkdir(exist_ok=True)
    (BUILD / "match_todo.json").write_text(json.dumps(rep["todo"], ensure_ascii=False, indent=1), encoding="utf-8")
    if "--report" not in sys.argv:
        write(doc)
        print("записано: data/breeds.json, data/breeds.csv, data/aliases.csv (%s)" % datetime.date.today().isoformat())


if __name__ == "__main__":
    main()
