#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Страница РКФ «Стандарты пород» → build/rkf.json: русские названия пород, номер FCI, породы, признанные только РКФ.

Источник — https://info.rkf.online/collection/443c7147-1bd1-56c4-8527-4244abc2f661 (одна страница, 10 групп).
Разбор — чистая функция parse_rkf; сеть только в main().

    python3 scripts/fetch_rkf.py [--refresh]
"""
import datetime
import html
import json
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache" / "rkf_standards.html"
OUT = ROOT / "build" / "rkf.json"
BASE = "https://info.rkf.online"
URL = BASE + "/collection/443c7147-1bd1-56c4-8527-4244abc2f661"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
LINK = re.compile(r'<a[^>]+href="(/(?:article|collection)/[^"?]+)"[^>]*>([\s\S]*?)</a>')


def _txt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def group_no(text):
    m = re.match(r"^([IVX]+)\s+группа FCI", text)
    return ROMAN.get(m.group(1)) if m else None


def split_line(text):
    """«Название (другое название) №97 (Порода признана …)» → поля. Примечание о признании в название не входит."""
    t = _txt(text)
    notes = re.findall(r"\(\s*(Порода признана[^)]*)\)", t)
    t = re.sub(r"\(\s*Порода признана[^)]*\)", " ", t)
    num = re.search(r"№\s*(\d+)", t)
    t = re.sub(r"№\s*\d+", " ", t)
    alt = [a.strip() for a in re.findall(r"\(([^)]+)\)", t) if a.strip()]
    name = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", t)).strip()
    rkf_notes = [n for n in notes if "РКФ" in n]
    return {"name_ru": name, "alt_ru": alt, "fci_number": int(num.group(1)) if num else None,
            "national": bool(rkf_notes), "rkf_provisional": any("предварительной" in n for n in rkf_notes)}


ISO = {"россия": "RU", "ссср": "RU", "сша": "US", "испания": "ES", "афганистан": "AF", "германия": "DE", "индия": "IN", "франция": "FR",
       "китай": "CN", "грузия": "GE", "литва": "LT", "юар": "ZA", "швеция": "SE"}


def parse_origin(page):
    """Страница стандарта: «ПРОИСХОЖДЕНИЕ : Россия.» → RU. Регион («Средняя Азия»), две страны или нет строки → None."""
    t = _txt(re.sub(r"<(script|style)[\s\S]*?</\1>", " ", re.sub(r"</(?:p|div|h\d|li)>", "\n. ", page)))
    m = re.search(r"(?:ПРОИСХОЖДЕНИЕ|Страна происхождения)\s*:\s*([^.*\n]+)", t, re.I)
    if not m:
        return None
    parts = [re.split(r"\s+(?=[А-ЯЁ]{4,})", x.strip())[0].lower() for x in m.group(1).split(",")]
    found = {ISO[x] for x in parts if x in ISO}
    return found.pop() if len(found) == 1 else None


def parse_rkf(page):
    out, group = [], None
    for m in LINK.finditer(page):
        href, text = m.group(1), _txt(m.group(2))
        if href.startswith("/collection/"):
            g = group_no(text)
            if g:
                group = g
            continue
        if group is None or not text:
            continue
        item = split_line(text)
        if not item["name_ru"]:
            continue
        item.update(group=group, url=BASE + href)
        out.append(item)
    return out


def main():
    if "--refresh" in sys.argv or not CACHE.exists():
        req = urllib.request.Request(URL, headers={"User-Agent": UA})
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_text(urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace"), encoding="utf-8")
    breeds = parse_rkf(CACHE.read_text(encoding="utf-8", errors="replace"))
    for b in breeds:  # у пород, признанных только РКФ, страны больше взять неоткуда
        if b["national"]:
            f = CACHE.parent / ("rkf_art_%s.html" % b["url"].rsplit("/", 1)[1])
            if "--refresh" in sys.argv or not f.exists():
                f.write_text(urllib.request.urlopen(urllib.request.Request(b["url"], headers={"User-Agent": UA}), timeout=60).read()
                             .decode("utf-8", "replace"), encoding="utf-8")
                time.sleep(0.5)
            b["country"] = parse_origin(f.read_text(encoding="utf-8"))
    odd = [b["name_ru"] for b in breeds if b["fci_number"] is None and not b["national"]]
    nums = [b["fci_number"] for b in breeds if b["fci_number"]]
    dup = sorted({n for n in nums if nums.count(n) > 1})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"fetched": datetime.date.today().isoformat(), "source": URL, "breeds": breeds},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print("  страна не разобрана:", "; ".join(b["name_ru"] for b in breeds if b["national"] and not b["country"]))
    print("РКФ: пород %d, с номером FCI %d, признаны только РКФ %d → %s" % (
        len(breeds), len(nums), sum(b["national"] for b in breeds), OUT))
    if odd:
        print("  без номера и без пометки РКФ:", "; ".join(odd))
    if dup:
        print("  номер FCI у нескольких строк:", dup)


if __name__ == "__main__":
    main()
