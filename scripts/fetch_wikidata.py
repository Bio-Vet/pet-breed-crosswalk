#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Породы собак и кошек из Wikidata → build/wikidata.json (QID, подписи, алиасы, статья русской Википедии, страна, AKC id).

Классы: Q39367 «порода собак», Q15852455 «разновидность породы собак», Q43577 «порода кошек».
Разбор ответа — чистая функция parse_sparql; сеть только в main().

    python3 scripts/fetch_wikidata.py [--refresh]
"""
import datetime
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
OUT = ROOT / "build" / "wikidata.json"
UA = "pet-breed-crosswalk/1.0 (open dataset build; https://github.com/Bio-Vet/pet-breed-crosswalk)"
CLASSES = [("dog", "breed", "Q39367"), ("dog", "variety", "Q15852455"), ("cat", "breed", "Q43577")]
QUERY = """SELECT ?b ?en ?ru ?ruwiki ?enwiki ?iso ?akc
 (GROUP_CONCAT(DISTINCT ?aen; separator="|") AS ?aliases_en) (GROUP_CONCAT(DISTINCT ?aru; separator="|") AS ?aliases_ru)
WHERE { ?b wdt:P31 wd:%s .
 OPTIONAL { ?b rdfs:label ?en FILTER(lang(?en)="en") }
 OPTIONAL { ?b rdfs:label ?ru FILTER(lang(?ru)="ru") }
 OPTIONAL { ?b skos:altLabel ?aen FILTER(lang(?aen)="en") }
 OPTIONAL { ?b skos:altLabel ?aru FILTER(lang(?aru)="ru") }
 OPTIONAL { ?rw schema:about ?b ; schema:isPartOf <https://ru.wikipedia.org/> ; schema:name ?ruwiki }
 OPTIONAL { ?ew schema:about ?b ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?enwiki }
 OPTIONAL { ?b wdt:P495 ?c . ?c wdt:P297 ?iso }
 OPTIONAL { ?b wdt:P13890 ?akc }
} GROUP BY ?b ?en ?ru ?ruwiki ?enwiki ?iso ?akc"""


def _v(row, key):
    return (row.get(key) or {}).get("value") or None


def _list(row, key):
    return sorted({a.strip() for a in (_v(row, key) or "").split("|") if a.strip()})


def parse_sparql(bindings, species, wd_class="breed"):
    """Строки ответа (по строке на страну) → по одной записи на QID."""
    out = {}
    for r in bindings:
        qid = _v(r, "b").rsplit("/", 1)[-1]
        if not re.match(r"^Q\d+$", qid):  # попадаются служебные узлы вида Q162427-S2
            continue
        it = out.get(qid)
        if it is None:
            ruwiki = _v(r, "ruwiki")
            it = out[qid] = {
                "qid": qid, "species": species, "wd_class": wd_class,
                "label_en": _v(r, "en"), "label_ru": _v(r, "ru"),
                "aliases_en": _list(r, "aliases_en"), "aliases_ru": _list(r, "aliases_ru"),
                "ruwiki_title": re.sub(r"\s*\([^)]*\)\s*$", "", ruwiki) if ruwiki else None,
                "ruwiki_url": "https://ru.wikipedia.org/wiki/" + ruwiki.replace(" ", "_") if ruwiki else None,
                "enwiki_title": _v(r, "enwiki"), "countries": [], "country": None, "akc_id": _v(r, "akc")}
        iso = _v(r, "iso")
        if iso and iso not in it["countries"]:
            it["countries"].append(iso)
    for it in out.values():
        it["countries"].sort()
        it["country"] = it["countries"][0] if len(it["countries"]) == 1 else None
    return list(out.values())


def fetch(cls, refresh=False):
    f = CACHE / ("wd_%s.json" % cls)
    if f.exists() and not refresh:
        return json.loads(f.read_text(encoding="utf-8"))["results"]["bindings"]
    url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(QUERY % cls)
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=180).read()
    CACHE.mkdir(exist_ok=True)
    f.write_bytes(raw)
    time.sleep(2)
    return json.loads(raw)["results"]["bindings"]


def main():
    refresh = "--refresh" in sys.argv
    items, seen = [], set()
    for species, wd_class, cls in CLASSES:
        for it in parse_sparql(fetch(cls, refresh), species, wd_class):
            if it["qid"] not in seen:  # элемент сразу двух классов берём по первому (порода важнее разновидности)
                seen.add(it["qid"])
                items.append(it)
    items.sort(key=lambda x: int(x["qid"][1:]))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"fetched": datetime.date.today().isoformat(), "source": "https://www.wikidata.org/", "items": items},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    for sp in ("dog", "cat"):
        xs = [x for x in items if x["species"] == sp]
        print("Wikidata %s: %d (разновидностей %d), с русской подписью %d, со статьёй ruwiki %d, со страной %d" % (
            sp, len(xs), sum(x["wd_class"] == "variety" for x in xs), sum(bool(x["label_ru"]) for x in xs),
            sum(bool(x["ruwiki_title"]) for x in xs), sum(bool(x["country"]) for x in xs)))


if __name__ == "__main__":
    main()
