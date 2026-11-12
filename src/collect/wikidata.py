"""List candidate works for one story from Wikidata, by Iconclass code.

Usage: python src/collect/wikidata.py <story> [<story> ...]

Reads  data/stories.json  (story -> Iconclass prefixes and verses)
Writes data/candidates/<story>.json : one work per painter, ordered so that the first N
       are spread over periods. src/collect/commons.py then checks and downloads them.
If data/candidates/<story>.manual.json exists (works added by hand, e.g. from the Alper
appendix), its works are put first.

Every field comes from Wikidata or Iconclass. Nothing is guessed:
  period   = fixed year bands (see period())
  style    = Wikidata "movement" of the work or of the painter, empty if none
  fame     = number of Wikipedia articles about the work: 5+ famous, 1-4 known, 0 obscure
  moment   = the English Iconclass text of the work's code
  painter_background = Wikidata "religion" of the painter. If Wikidata has none, the tag from
           data/painters.json (tagged by hand from art-history knowledge, with a basis and a confidence).
           These tags need a human check before they are used in an analysis.
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

from commons import ROOT, get

SPARQL = "https://query.wikidata.org/sparql"
SKIP_TYPES = re.compile(r"sculpt|statue|relief|tapestry|stained|glass|plate|dish|medal|furniture|ceramic", re.I)
BANDS = [(1400, "Medieval"), (1600, "Renaissance"), (1750, "Baroque"), (1800, "18th century"),
         (1900, "19th century"), (9999, "Modern")]
RELIGION = {"catholic": "catholic", "protestant": "protestant", "lutheran": "protestant", "calvin": "protestant",
            "reformed": "protestant", "anglican": "protestant", "mennonit": "protestant", "juda": "jewish",
            "jewish": "jewish", "atheis": "secular"}

QUERY = """
SELECT ?p ?pLabel ?img ?ic ?inception ?links
  (GROUP_CONCAT(DISTINCT ?typeL; separator="|") AS ?type)
  (GROUP_CONCAT(DISTINCT ?cL; separator="|") AS ?painter)
  (GROUP_CONCAT(DISTINCT ?relL; separator="|") AS ?religion)
  (GROUP_CONCAT(DISTINCT ?countryL; separator="|") AS ?country)
  (GROUP_CONCAT(DISTINCT ?moveL; separator="|") AS ?movement)
  (GROUP_CONCAT(DISTINCT ?collL; separator="|") AS ?museum)
  (MIN(?born) AS ?birth) (MAX(?died) AS ?death)
WHERE {
  ?p wdt:P1257 ?ic ; wdt:P18 ?img ; wikibase:sitelinks ?links .
  FILTER(STRSTARTS(?ic, "%s"))
  OPTIONAL { ?p wdt:P31 ?t . ?t rdfs:label ?typeL . FILTER(LANG(?typeL) = "en") }
  OPTIONAL { ?p wdt:P571 ?inception }
  OPTIONAL { ?p wdt:P195 ?coll . ?coll rdfs:label ?collL . FILTER(LANG(?collL) = "en") }
  OPTIONAL { ?p wdt:P135 ?m1 . ?m1 rdfs:label ?moveL . FILTER(LANG(?moveL) = "en") }
  OPTIONAL {
    ?p wdt:P170 ?c . ?c rdfs:label ?cL . FILTER(LANG(?cL) = "en")
    OPTIONAL { ?c wdt:P140 ?rel . ?rel rdfs:label ?relL . FILTER(LANG(?relL) = "en") }
    OPTIONAL { ?c wdt:P27 ?country . ?country rdfs:label ?countryL . FILTER(LANG(?countryL) = "en") }
    OPTIONAL { ?c wdt:P135 ?m2 . ?m2 rdfs:label ?moveL . FILTER(LANG(?moveL) = "en") }
    OPTIONAL { ?c wdt:P569 ?born }
    OPTIONAL { ?c wdt:P570 ?died }
  }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,nl,fr,de,it,es" }
}
GROUP BY ?p ?pLabel ?img ?ic ?inception ?links
"""


def period(year):
    return next(name for limit, name in BANDS if year < limit) if year else ""


def year_of(s):
    m = re.search(r"-?\d{4}", s or "")
    return int(m.group()) if m else 0


def background(religion):
    return next((v for k, v in RELIGION.items() if k in religion.lower()), "unknown")


def spread(works):
    """Round robin over periods, so the first N works cover all periods."""
    by = {}
    for w in works:
        by.setdefault(w["period"], []).append(w)
    out = []
    while any(by.values()):
        for name in [n for _, n in BANDS] + [""]:
            if by.get(name):
                out.append(by[name].pop(0))
    return out


def names(painter):
    return [w for w in re.findall(r"[^\W\d_]{4,}", painter.lower()) if w not in ("elder", "younger", "unknown")]


def same_painter(a, b):
    """True if the last name of one appears in the other ("Rembrandt" and "Rembrandt van Rijn")."""
    a, b = names(a), names(b)
    return bool(a and b) and (a[-1] in b or b[-1] in a)


def candidates(story, cfg):
    texts, works = {}, {}
    for prefix in cfg["iconclass"]:
        q = urllib.parse.urlencode({"format": "json", "query": QUERY % prefix})
        for b in json.loads(get(f"{SPARQL}?{q}"))["results"]["bindings"]:
            v = {k: x["value"] for k, x in b.items()}
            if SKIP_TYPES.search(v.get("type", "")) or v["p"].rsplit("/", 1)[1] in cfg.get("exclude", {}):
                continue  # "exclude" in stories.json: works that failed the check by eye, with the reason
            code = v["ic"]
            if code not in texts:
                texts[code] = json.loads(get(f"https://iconclass.org/{urllib.parse.quote(code)}.json"))["txt"]["en"]
            # year of the work; if missing, the painter's active years stay in notes
            year = year_of(v.get("inception"))
            links = int(v["links"])
            painter = v.get("painter") or "unknown"
            notes = [f"type: {v['type']}"] if v.get("type") else []
            if not year and v.get("birth"):
                notes.append(f"painter lived {year_of(v['birth'])}-{year_of(v.get('death')) or '?'}")
                year_for_period = year_of(v["birth"]) + 35
            else:
                year_for_period = year
            if "|" in painter:
                notes.append("several creators on Wikidata")
            w = {
                "commons_title": "File:" + urllib.parse.unquote(v["img"].rsplit("/", 1)[1]),
                "painting_title": v["pLabel"],
                "painter": painter,
                "year": str(year or ""),
                "period": period(year_for_period),
                "style": v.get("movement", ""),
                "country": v.get("country", ""),
                "painter_background": background(v.get("religion", "")),
                "background_basis": f"Wikidata religion: {v['religion']}" if v.get("religion") else "",
                "museum": v.get("museum") or "unknown",
                "verses": next(vs for p, vs in sorted(cfg["verses"].items(), key=lambda x: -len(x[0])) if code.startswith(p)),
                "moment": texts[code],
                "in_alper": False,
                "found_by": "wikidata",
                "fame": "famous" if links >= 5 else "known" if links else "obscure",
                "notes": "; ".join(notes + [f"iconclass {code}", v["p"].rsplit("/", 1)[1]]),
                "_links": links,
            }
            key = painter if painter != "unknown" else v["p"]
            if key not in works or links > works[key]["_links"]:  # one work per painter: the best known
                works[key] = w
    out = spread(sorted(works.values(), key=lambda w: (-w["_links"], w["painter"])))
    for w in out:
        del w["_links"]
    return out


if __name__ == "__main__":
    assert period(1657) == "Baroque" and period(1300) == "Medieval" and period(0) == ""
    assert year_of("1657-01-01T00:00:00Z") == 1657 and year_of("") == 0
    assert same_painter("Rembrandt", "Rembrandt van Rijn") and not same_painter("Jan Victors", "Jan Steen")
    assert not same_painter("Cornelis Cornelisz van Haarlem", "Cornelis van Poelenburgh") and not same_painter("unknown", "unknown")
    assert background("Catholic Church") == "catholic" and background("") == "unknown"
    stories = json.loads((ROOT / "data/stories.json").read_text(encoding="utf-8"))
    tagfile = ROOT / "data/painters.json"
    tags = json.loads(tagfile.read_text(encoding="utf-8")) if tagfile.exists() else {}
    sefaria = json.loads((ROOT / "data/sefaria.json").read_text(encoding="utf-8"))  # Commons title -> Sefaria sheet
    for s in sys.argv[1:]:
        manual = ROOT / "data/candidates" / f"{s}.manual.json"
        first = json.loads(manual.read_text(encoding="utf-8")) if manual.exists() else []
        for w in first:
            w["found_by"] = "manual"
            w["period"] = period(year_of(w.get("year"))) or w.get("period", "")  # same year bands as the automatic list
        taken = [w["painter"] for w in first if w.get("commons_title")]
        files = {w["commons_title"] for w in first}  # the same file under another spelling of the painter
        # a work that is on a Sefaria sheet is kept even if the painter already has a hand-added work
        works = first + [w for w in candidates(s, stories[s]) if w["commons_title"] not in files
                         and (w["commons_title"] in sefaria or not any(same_painter(w["painter"], t) for t in taken))]
        for w in works:
            w["in_sefaria"] = w.get("in_sefaria") or sefaria.get(w["commons_title"], "")
        for w in works:
            tag = tags.get(w["painter"])
            if tag and w["painter_background"] == "unknown":
                w["painter_background"] = tag["background"]
                w["background_basis"] = f"tagged ({tag['confidence']} confidence): {tag['basis']}"
        (ROOT / "data/candidates" / f"{s}.json").write_text(json.dumps(works, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{s}: {len(works)} candidates ({len(first)} by hand), {len({w['painter'] for w in works})} painters")
