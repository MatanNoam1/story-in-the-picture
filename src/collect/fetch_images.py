"""Get the corpus images on a new machine (the cluster) without the original download step.

    python src/collect/fetch_images.py            # download every missing image from Commons, then check it
    python src/collect/fetch_images.py --check    # only compare data/raw/ with data/images.sha256
    python src/collect/fetch_images.py --manifest # write data/images.sha256 from the local images (done once)

Reads data/benchmark/*.csv and asks Commons for the same thumbnail width that commons.py took, so the file
names and, as long as Commons serves the same thumbnail, the bytes are the same. The check against the
manifest says which images differ; copying data/raw/ from a machine that has it is the exact fallback.
"""
import csv
import glob
import hashlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commons import WIDTHS, commons_info, get  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data" / "images.sha256"


def rows():
    return [r for f in sorted(glob.glob(str(ROOT / "data/benchmark/*.csv"))) for r in csv.DictReader(open(f, encoding="utf-8-sig"))
            if r["image_file"]]


def path(r):
    return ROOT / "data/raw" / r["story"] / r["image_file"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def manifest():
    lines = [f"{sha(path(r))}  {r['story']}/{r['image_file']}" for r in rows()]
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} images -> {MANIFEST.relative_to(ROOT)}")


def check():
    want = dict(line.split("  ", 1)[::-1] for line in MANIFEST.read_text(encoding="utf-8").split("\n") if line)
    missing = [n for n in want if not (ROOT / "data/raw" / n).exists()]
    differ = [n for n in want if n not in missing and sha(ROOT / "data/raw" / n) != want[n]]
    print(f"{len(want)} images: {len(want) - len(missing) - len(differ)} same, {len(differ)} differ, {len(missing)} missing")
    for n in differ + missing:
        print("  ", "differs" if n in differ else "missing", n)
    return not missing and not differ


def fetch():
    todo = [r for r in rows() if not path(r).exists()]
    print(f"{len(todo)} images to download")
    for width in WIDTHS:  # same width rule as commons.py: the largest standard width below the original
        group = [r for r in todo if next((x for x in WIDTHS if x < int(r["width"])), WIDTHS[-1]) == width]
        if not group:
            continue
        info = commons_info([r["commons_title"] for r in group], width)
        for r in group:
            ii = info.get(r["commons_title"])
            if not ii:
                print("   not on Commons:", r["id"], r["commons_title"])
                continue
            path(r).parent.mkdir(parents=True, exist_ok=True)
            path(r).write_bytes(get(ii["thumburl"]))
            print("  ", r["id"])
            time.sleep(4)  # Commons blocks fast downloads


if __name__ == "__main__":
    if "--manifest" in sys.argv:
        manifest()
    elif "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    else:
        fetch()
        sys.exit(0 if check() else 1)
