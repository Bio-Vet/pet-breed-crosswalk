#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Официальная номенклатура FCI → build/fci.json.

Источник — страницы групп https://www.fci.be/en/nomenclature/<N>-….html (порода, номер, секция,
страна, разновидности) и список временно признанных пород provisoire.aspx.
Разбор — чистые функции (parse_group, parse_provisional); сеть только в main().

    python3 scripts/fetch_fci.py [--refresh]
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
CACHE = ROOT / "cache"
OUT = ROOT / "build" / "fci.json"
BASE = "https://www.fci.be"
INDEX = BASE + "/en/Nomenclature/"
UA = "Mozilla/5.0 (pet-breed-crosswalk; open dataset build)"

# Страны так, как их пишет FCI, → ISO 3166-1 alpha-2. Чего нет в таблице — None (и строка в отчёте main()).
COUNTRY = {
    "AFGHANISTAN": "AF", "ARGENTINA": "AR", "AUSTRALIA": "AU", "AUSTRIA": "AT", "BELGIUM": "BE", "BOSNIA AND HERZEGOVINA": "BA",
    "BRAZIL": "BR", "BULGARIA": "BG", "CANADA": "CA", "CHILE": "CL", "CHINA": "CN", "COLOMBIA": "CO", "CROATIA": "HR", "CUBA": "CU",
    "CZECH REPUBLIC": "CZ", "DENMARK": "DK", "ESTONIA": "EE", "FINLAND": "FI", "FRANCE": "FR", "GERMANY": "DE", "GREAT BRITAIN": "GB", "ENGLAND": "GB",
    "GREECE": "GR", "GREENLAND": "GL", "HUNGARY": "HU", "ICELAND": "IS", "INDONESIA": "ID", "IRAN": "IR", "IRELAND": "IE", "ISRAEL": "IL",
    "ITALY": "IT", "JAPAN": "JP", "KAZAKHSTAN": "KZ", "KOREA (REPUBLIC OF)": "KR", "REPUBLIC OF KOREA": "KR", "LATVIA": "LV",
    "LITHUANIA": "LT", "MADAGASCAR": "MG", "MALI": "ML", "MALTA": "MT", "MEXICO": "MX", "MONTENEGRO": "ME", "MOROCCO": "MA",
    "NORTH MACEDONIA": "MK", "REPUBLIC OF NORTH MACEDONIA": "MK", "NORWAY": "NO", "PERU": "PE", "POLAND": "PL", "PORTUGAL": "PT",
    "ROMANIA": "RO", "RUSSIA": "RU", "SERBIA": "RS", "SLOVAKIA": "SK", "SLOVENIA": "SI", "SOUTH AFRICA": "ZA", "SPAIN": "ES",
    "SWEDEN": "SE", "SWITZERLAND": "CH", "TAIWAN": "TW", "THAILAND": "TH", "THE NETHERLANDS": "NL", "NETHERLANDS": "NL",
    "TURKEY": "TR", "TÜRKIYE": "TR", "UKRAINE": "UA", "UNITED STATES OF AMERICA": "US", "U.S.A.": "US", "URUGUAY": "UY",
    "VENEZUELA": "VE", "VIETNAM": "VN", "ZIMBABWE": "ZW", "BELARUS": "BY", "AZERBAIJAN": "AZ", "TURKMENISTAN": "TM",
    "UZBEKISTAN": "UZ", "KYRGYZSTAN": "KG", "TAJIKISTAN": "TJ", "GEORGIA": "GE", "ARMENIA": "AM", "MOLDOVA": "MD", "EGYPT": "EG",
    "RUSSIAN FEDERATION": "RU", "NORTHERN RUSSIA": "RU", "SIBERIA": "RU", "TIBET (CHINA)": "CN",
    "TUNISIA": "TN", "ALGERIA": "DZ", "LUXEMBOURG": "LU", "SRI LANKA": "LK", "INDIA": "IN", "PHILIPPINES": "PH", "MALAYSIA": "MY",
}

# Регионы и исчезнувшие государства в графе «страна» у FCI: кода ISO у них нет, country остаётся пустым.
NOT_A_COUNTRY = {"CENTRAL AFRICA", "CENTRAL MEDITERRANEAN BASIN", "MIDDLE EAST", "CZECHOSLOVAKIA"}

TOKEN = re.compile(
    r'_SectionLabel_\d+"><b>Section (?P<sec>\d+) : </b>(?P<secname>[^<]*)</span>'
    r'|SousSectionLabel_\d+">(?P<sub>[^<]+)</span>'
    r'|PaysLabel_\d+">(?P<pays>[^<]+)<'
    r'|class="nom" href="(?P<href>/en/nomenclature/[^"]*-\d+\.html)">(?P<breed>[^<]+)</a>'
    r'|class="variete">\s*<span[^>]*>(?P<var>[^<]*)<'
    r'|class="sousvariete">\s*<span[^>]*>(?P<sv>[^<]*)<')


def _txt(s):
    return re.sub(r"\s+", " ", html.unescape(s or "")).strip()


def split_name(label):
    """«ORIGINAL (97) (ENGLISH)» → (97, 'ENGLISH', 'ORIGINAL'); «ENGLISH (211)» → (211, 'ENGLISH', None)."""
    m = re.match(r"^(.*?)\s*\((\d+)\)\s*(?:\((.*)\))?\s*$", _txt(label))
    if not m:
        raise ValueError("не разобрано название породы: %r" % label)
    first, num, second = m.group(1).strip(), int(m.group(2)), (m.group(3) or "").strip()
    return (num, second, first) if second else (num, first, None)


def country_iso(name):
    return COUNTRY.get(_txt(name).upper())


def one_country(countries):
    """Код страны, если он один (в т. ч. «NORTHERN RUSSIA, SIBERIA» → RU); несколько стран или регион — None."""
    codes = {country_iso(c) for c in countries}
    return codes.pop() if len(codes) == 1 else None


def parse_group(page):
    """Страница группы → список пород в порядке страницы."""
    g = re.search(r"<h2>\s*<span[^>]*>Group</span>\s*<span[^>]*>(\d+)</span>", page)
    if not g:
        raise ValueError("на странице нет заголовка группы")
    group = int(g.group(1))
    sec = secname = sub = None
    countries = []
    out, cur, var = [], None, None
    for m in TOKEN.finditer(page):
        if m.group("sec"):
            sec, secname, sub = int(m.group("sec")), _txt(m.group("secname")), None
        elif m.group("sub"):
            sub = _txt(m.group("sub"))
        elif m.group("pays"):
            countries = [c.strip() for c in re.sub(r"^\d+\.\s*", "", _txt(m.group("pays"))).split(",") if c.strip()]
        elif m.group("href"):
            num, en, orig = split_name(m.group("breed"))
            cur = {"number": num, "name_en": en, "name_orig": orig, "group": group, "section": sec, "section_name": secname,
                   "subsection": sub, "countries": list(countries),
                   "country": one_country(countries),
                   "varieties": [], "url": BASE + m.group("href")}
            out.append(cur)
            var = None
        elif m.group("var") is not None and cur is not None:
            name = re.sub(r"^[a-z]\)\s*", "", _txt(m.group("var")))
            if name:
                var = {"name": name, "sub": []}
                cur["varieties"].append(var)
        elif m.group("sv") is not None and var is not None:
            name = _txt(m.group("sv"))
            if name:
                var["sub"].append(name)
    return out


def _label(page, name):
    m = re.search(r'id="ContentPlaceHolder1_%s"[^>]*>([^<]*)<' % name, page)
    return _txt(m.group(1)) if m else ""


def parse_breed_page(page, url):
    """Страница одной породы (нужна временно признанным: на страницах групп их нет). Номера секции на ней нет —
    только название; номер подставляет main() по названиям секций той же группы."""
    en, orig = _label(page, "NomEnLabel"), _label(page, "NomOrigineLabel")
    g = re.match(r"n°\s*(\d+)", _label(page, "GroupeHyperLink"))
    if not (en or orig) or not g or not _label(page, "NumeroLabel").isdigit():
        raise ValueError("не разобрана страница породы %s" % url)
    countries = [c.strip() for c in _label(page, "PaysOrigineLabel").split(",") if c.strip()]
    varieties, var = [], None
    for m in re.finditer(r'VarietesRepeater_(?:SousVarietesRepeater_\d+_)?(Sous)?VarieteLabel_\d+"[^>]*>([^<]*)<', page):
        name = re.sub(r"^[a-z]\)\s*", "", _txt(m.group(2)))
        if not name:
            continue
        if m.group(1) and var is not None:
            var["sub"].append(name)
        elif not m.group(1):
            var = {"name": name, "sub": []}
            varieties.append(var)
    return {"number": int(_label(page, "NumeroLabel")), "name_en": en or orig, "name_orig": orig if en and orig != en else None,
            "group": int(g.group(1)), "section": None, "section_name": _label(page, "SectionLabel") or None, "subsection": None,
            "countries": countries, "country": one_country(countries),
            "varieties": varieties, "url": url}


def parse_provisional(page):
    """Страница временно признанных пород → множество номеров FCI."""
    return set(provisional_urls(page))


def provisional_urls(page):
    return {int(n): BASE + href for href, n in re.findall(r'class="nom"[^>]*href="(/en/nomenclature/[^"]*-(\d+)\.html)"', page)}


def group_urls(index):
    names = sorted(set(re.findall(r"/en/nomenclature/(\d+-[^\"]+\.html)", index)), key=lambda s: int(s.split("-")[0]))
    return [BASE + "/en/nomenclature/" + n for n in names]


def get(url, name, refresh=False):
    f = CACHE / name
    if f.exists() and not refresh:
        return f.read_text(encoding="utf-8", errors="replace")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    CACHE.mkdir(exist_ok=True)
    f.write_text(page, encoding="utf-8")
    time.sleep(1)  # вежливая пауза
    return page


def main():
    refresh = "--refresh" in sys.argv
    urls = group_urls(get(INDEX, "fci_index.html", refresh))
    if len(urls) != 10:
        sys.exit("ожидалось 10 групп FCI, найдено %d" % len(urls))
    breeds = []
    for u in urls:
        n = int(u.rsplit("/", 1)[1].split("-")[0])
        breeds += parse_group(get(u, "fci_g%d.html" % n, refresh))
    prov = provisional_urls(get(BASE + "/en/nomenclature/provisoire.aspx", "fci_provisoire.aspx.html", refresh))
    have = {b["number"] for b in breeds}
    sections = {(b["group"], b["section_name"]): b["section"] for b in breeds if b["section_name"]}
    for num, url in sorted(prov.items()):
        if num in have:
            continue
        b = parse_breed_page(get(url, "fci_b%d.html" % num, refresh), url)
        b["section"] = sections.get((b["group"], b["section_name"]))
        breeds.append(b)
    for b in breeds:
        b["status"] = "provisional" if b["number"] in prov else "definitive"
    breeds.sort(key=lambda b: b["number"])
    missing = sorted({c for b in breeds for c in b["countries"] if not country_iso(c) and c.upper() not in NOT_A_COUNTRY})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"fetched": datetime.date.today().isoformat(), "source": INDEX, "breeds": breeds},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print("FCI: пород %d (временно признанных %d), с разновидностями %d → %s" % (
        len(breeds), sum(b["status"] == "provisional" for b in breeds), sum(bool(b["varieties"]) for b in breeds), OUT))
    if missing:
        print("  страны без кода ISO:", ", ".join(missing))
    lost = set(prov) - {b["number"] for b in breeds}
    if lost:
        print("  временно признанные, которых нет на страницах групп:", sorted(lost))


if __name__ == "__main__":
    main()
