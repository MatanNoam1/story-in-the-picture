"""Build one story of the corpus from a candidates file.

Usage: python src/collect/commons.py <story>

Reads  data/candidates/<story>.json  (hand-checked list of works, see data/candidates/BRIEF.md)
Checks every Wikimedia Commons title against the Commons API, downloads the image to
data/raw/<story>/ (not tracked in git), and writes data/benchmark/<story>.csv.
Also writes data/raw/<story>/_contact.jpg, a sheet of thumbnails for a visual check.
"""
import csv
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "corpus-collector/0.1 (academic research)"}
WIDTHS = (1920, 1280, 960, 500)  # Commons serves only standard thumbnail widths; we take the largest that fits
MIN_AUTO = 960  # narrower works on the automatic list are skipped
MAX_AUTO = 25  # works per story taken from the automatic (Wikidata) list; works added by hand are all kept
OK_LICENSE = re.compile(r"public domain|^pd|cc0|no restrictions", re.I)

COLUMNS = [
    "id", "story", "painting_title", "painter", "year", "period", "style", "country",
    "painter_background", "background_basis", "museum", "verses", "moment", "fame",
    "in_alper", "in_sefaria", "set", "found_by", "image_file", "commons_title", "source_url", "license",
    "commons_artist", "commons_date", "width", "height", "sha1", "flags", "notes",
]


def get(url):
    for wait in (0, 15, 60, 180):  # Commons answers 429 when asked too fast
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:  # network errors only; retried, then raised
            err = e
    raise err


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(s or "")))).strip()


def commons_info(titles, width):
    """title -> imageinfo dict (missing titles are absent)."""
    out = {}
    for i in range(0, len(titles), 40):
        q = urllib.parse.urlencode({
            "action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|size|sha1|extmetadata", "iiurlwidth": width,
            "titles": "|".join(titles[i:i + 40]),
        })
        data = json.loads(get(f"{API}?{q}"))["query"]
        renamed = {n["to"]: n["from"] for n in data.get("normalized", [])}
        for page in data["pages"].values():
            if "imageinfo" in page:
                out[renamed.get(page["title"], page["title"])] = page["imageinfo"][0]
    return out


def surname_in(painter, artist):
    words = [w for w in re.findall(r"[^\W\d_]{4,}", painter.lower()) if w not in ("master", "after", "workshop", "unknown")]
    return not words or any(w in artist.lower() for w in words)


def build(story):
    works = json.loads((ROOT / "data/candidates" / f"{story}.json").read_text(encoding="utf-8"))
    raw = ROOT / "data/raw" / story
    raw.mkdir(parents=True, exist_ok=True)
    titles = [w["commons_title"] for w in works if w.get("commons_title")]
    thumbs = {width: commons_info(titles, width) for width in WIDTHS}
    info = thumbs[WIDTHS[0]]

    rows, seen_sha, auto = [], {}, 0
    for w in works:
        if w.get("found_by") != "manual" and auto >= MAX_AUTO:
            continue  # the rest of the automatic list stays in the candidates file as a reserve
        if w.get("found_by") != "manual" and info.get(w["commons_title"], {}).get("width", 0) < MIN_AUTO:
            continue
        row = {c: w.get(c, "") for c in COLUMNS}
        row.update(id=f"{story}-{len(rows) + 1:02d}", story=story, set="benchmark", commons_title=w.get("commons_title") or "")
        flags = []
        ii = info.get(w.get("commons_title") or "")
        if not w.get("commons_title"):
            flags.append("no_image")
        elif not ii:
            flags.append("title_not_found")
        else:
            meta = {k: plain(v.get("value", "")) for k, v in ii.get("extmetadata", {}).items()}
            row.update(
                source_url=ii["descriptionurl"], license=meta.get("LicenseShortName", ""),
                commons_artist=meta.get("Artist", "")[:120], commons_date=meta.get("DateTimeOriginal", "")[:60],
                width=ii["width"], height=ii["height"], sha1=ii["sha1"],
            )
            if not OK_LICENSE.search(row["license"]):
                flags.append("check_license")
            if ii["width"] < 800:
                flags.append("small_image")
            if ii["sha1"] in seen_sha:
                flags.append(f"same_file_as_{seen_sha[ii['sha1']]}")
            seen_sha[ii["sha1"]] = row["id"]
            if not surname_in(w.get("painter", ""), row["commons_artist"] + " " + w["commons_title"]):
                flags.append("check_painter")
            ext = ".png" if ii["url"].lower().endswith(".png") else ".jpg"
            target = raw / f"{row['id']}-{ii['sha1'][:8]}{ext}"  # hash in the name: an old file is never reused for another work
            if "check_license" not in flags:
                if not target.exists():
                    width = next((x for x in WIDTHS if x < ii["width"]), WIDTHS[-1])  # never the original: Commons blocks it
                    target.write_bytes(get(thumbs[width][w["commons_title"]]["thumburl"]))
                    time.sleep(4)  # Commons blocks fast downloads
                row["image_file"] = target.name
                if grayscale(target):
                    flags.append("grayscale")  # a print, a drawing, or an old black and white photo of a painting
                auto += w.get("found_by") != "manual"
        row["flags"] = ";".join(flags)
        rows.append(row)

    out = ROOT / "data/benchmark" / f"{story}.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=COLUMNS)
        wr.writeheader()
        wr.writerows(rows)

    with_image = [r for r in rows if r["image_file"]]
    painters = {r["painter"] for r in with_image}
    print(f"{story}: {len(rows)} works, {len(with_image)} with image, {len(painters)} distinct painters with image")
    for r in rows:
        if r["flags"]:
            print(f"  {r['id']} {r['painter'][:30]:30} {r['flags']}")
    if len(painters) < 10:
        print("  WARNING: fewer than 10 distinct painters with an image")
    contact_sheet(raw, with_image)
    return rows


def grayscale(path):
    from PIL import Image, ImageStat
    im = Image.open(path).convert("HSV")
    im.thumbnail((200, 200))
    return ImageStat.Stat(im).mean[1] < 20  # mean saturation out of 255


def contact_sheet(raw, rows, cell=300, cols=6):
    from PIL import Image, ImageDraw
    sheet = Image.new("RGB", (cols * cell, ((len(rows) + cols - 1) // cols) * (cell + 20)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, r in enumerate(rows):
        im = Image.open(raw / r["image_file"]).convert("RGB")
        im.thumbnail((cell - 6, cell - 6))
        x, y = (i % cols) * cell, (i // cols) * (cell + 20)
        sheet.paste(im, (x + 3, y + 3))
        draw.text((x + 4, y + cell), f"{r['id'][-2:]} {r['painter'][:38]}".encode("ascii", "replace").decode(), fill="black")
    sheet.save(raw / "_contact.jpg", quality=85)


if __name__ == "__main__":
    assert surname_in("Peter Paul Rubens", "Peter Paul Rubens (1577-1640)")
    assert not surname_in("Jan Victors", "Rembrandt")
    assert plain("<a href='x'>Guercino</a>&nbsp; 1657") == "Guercino 1657"
    for s in sys.argv[1:]:
        build(s)
