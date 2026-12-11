#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Породы кошек и кто их признаёт → build/cats.json.

Источники:
  • WCF EMS Code (https://wcf.de/pdf-en/WCF-EMS_EN.pdf) — порода, код EMS и список организаций, которые её признают
    (WCF, CFA, FIFE, TICA и национальные). «ALL» — все члены WCC, то есть и все четыре.
  • FIFe, список пород (https://fifeweb.org/cats/breeds/) — сверка: код есть у FIFe → fife = true.
  • CFA, карта сайта с её 45 породами (https://cfa.org/breed-sitemap.xml): таблица WCF о чужих реестрах неполна.
Сайт TICA роботам закрыт (403), её признание берётся из таблицы WCF: есть в ней → true, нет → неизвестно.
Разбор — чистые функции parse_wcf_ems и parse_fife. PDF в текст переводит PyMuPDF (нужен только для выгрузки).

    python3 scripts/fetch_cats.py [--refresh]
"""
import datetime
import html
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
OUT = ROOT / "build" / "cats.json"
WCF_PDF = "https://wcf.de/pdf-en/WCF-EMS_EN.pdf"
FIFE = "https://fifeweb.org/cats/breeds/"
CFA = "https://cfa.org/breed-sitemap.xml"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
ORGS = ("WCF", "CFA", "FIFE", "TICA", "ACF", "CCCA", "GCCF", "NZCF", "SACC", "LOOF")
MAIN = {"wcf": "WCF", "fife": "FIFE", "tica": "TICA", "cfa": "CFA"}


TOKEN = re.compile(r"(?<![A-Za-z])(ALL|WCF|CFA|FIFE|TICA|ACF|CCCA|GCCF|NZCF|SACC|LOOF)(?![A-Za-z])")


def _orgs(line):
    """«WCF – TICA – LOOF -» → ['WCF','TICA','LOOF']; «blue: ALL / white: only WCF» → ['ALL','WCF']; нет организаций → []."""
    out = []
    for t in TOKEN.findall(line):
        if t not in out:
            out.append(t)
    return out


def parse_wcf_ems(text):
    """Таблица WCF: строки «название / код / кто признаёт». Коды — WCF, у FIFe свои (BSH у WCF — бразильская)."""
    lines = [l.strip() for l in text.split("\n")]
    lines = [l for l in lines if l]
    is_code = lambda k: k < len(lines) and re.fullmatch(r"[A-Z]{3}", lines[k]) is not None  # noqa: E731
    out, cat, i = [], None, 0
    while i < len(lines):
        l = lines[i]
        m = re.match(r"^CATEGORY\s+\d+\s*-\s*(.+)$", l)
        if m:
            cat = re.sub(r"\s+GROUP$", "", m.group(1).strip())
            i += 1
            continue
        if cat and re.search(r"COLOURS?$", l) and l.isupper():
            break  # дальше коды окрасов, не породы
        if cat and is_code(i + 1):
            # третья строка — «кто признаёт», если это не название следующей породы (за ним шёл бы её код)
            raw = lines[i + 2] if i + 2 < len(lines) and not is_code(i + 3) and not lines[i + 2].startswith("CATEGORY") else ""
            rec = _orgs(raw)
            if not rec:
                raw = ""
            name = re.sub(r"\s*\*+\s*$", "", l)
            if not name.lower().startswith(("non recognized", "household pet")):  # служебные строки, не породы
                every = "ALL" in rec
                out.append({"name_en": name, "ems": lines[i + 1], "category": cat,
                            "registries": {k: bool(every or v in rec) for k, v in MAIN.items()},
                            "recognized_by": [r for r in rec if r != "ALL"] if not every else ["ALL"] + [r for r in rec if r != "ALL"],
                            "recognized_raw": raw})
            i += 3 if raw else 2
            continue
        i += 1
    return out


def parse_fife(page):
    """<h3>PER – Persian</h3> → {'PER': 'Persian'}; заголовки без кода EMS пропускаются."""
    out = {}
    for h in re.findall(r"<h3[^>]*>([\s\S]*?)</h3>", page):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")).strip()
        m = re.match(r"^([A-Z]{3})\s*[–—-]\s*(.+)$", t)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def parse_cfa(xml):
    """Карта сайта CFA → {«havana-brown»: адрес страницы породы}."""
    return {m.group(2): m.group(1) for m in re.finditer(r"<loc>(https://cfa\.org/breed/([a-z0-9-]+)/)</loc>", xml)}


def _get(url, name, refresh, binary=False):
    f = CACHE / name
    if f.exists() and not refresh:
        return f.read_bytes() if binary else f.read_text(encoding="utf-8", errors="replace")
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()
    CACHE.mkdir(exist_ok=True)
    f.write_bytes(raw)
    return raw if binary else raw.decode("utf-8", "replace")


def main():
    refresh = "--refresh" in sys.argv
    txt = CACHE / "WCF-EMS_EN.txt"
    if refresh or not txt.exists():
        import fitz  # PyMuPDF
        pdf = fitz.open(stream=_get(WCF_PDF, "WCF-EMS_EN.pdf", refresh, binary=True), filetype="pdf")
        txt.write_text("\n".join(p.get_text() for p in pdf), encoding="utf-8")
    text = txt.read_text(encoding="utf-8")
    wcf = parse_wcf_ems(text)
    fife = {k: v for k, v in parse_fife(_get(FIFE, "cat_fifeweb_org_cats_breeds_.html", refresh)).items() if k not in ("HCL", "HCS")}  # домашняя кошка — не порода
    cfa = parse_cfa(_get(CFA, "cfa_breed_sitemap.xml", refresh))
    m = re.search(r"Actualized\s+(\d{4}-\d{2}-\d{2})", text)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"fetched": datetime.date.today().isoformat(), "wcf_table_date": m.group(1) if m else None,
                               "sources": {"wcf": WCF_PDF, "fife": FIFE, "cfa": CFA}, "wcf": wcf, "fife": fife, "cfa": cfa}, ensure_ascii=False, indent=1), encoding="utf-8")
    cnt = {k: sum(b["registries"][k] for b in wcf) for k in MAIN}
    print("Кошки: в таблице WCF %d строк (признают: WCF %d, FIFe %d, TICA %d, CFA %d), таблица от %s; в списке FIFe %d пород, CFA %d → %s" % (
        len(wcf), cnt["wcf"], cnt["fife"], cnt["tica"], cnt["cfa"], m.group(1) if m else "?", len(fife), len(cfa), OUT))
    empty = [b["name_en"] for b in wcf if not b["recognized_by"]]
    if empty:
        print("  без списка организаций:", "; ".join(empty))


if __name__ == "__main__":
    main()
