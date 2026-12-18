"""Split each story into a learning set and a test set, and write it to the `set` column.

    python src/split.py            # 30% learn, the rest test
    python src/split.py --check    # only check that no work is in both sets

Rules (D4 in the requirements):
- Works with an expert reading on a Sefaria sheet (`in_sefaria`) are the stage 2 answer key, so they go to test.
- Works from the Alper appendix go to test, so we can compare with his results.
- Works without an image are left out of both sets (`set` = none).
- The rest of each story is ordered by a hash of its id (stable, not random per run), and the first 30%
  go to learn, balanced by fame (famous / known / obscure) so both sets have all three.
"""
import argparse
import csv
import glob
import hashlib
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "data", "benchmark")


def load(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows, list(rows[0].keys())


def assign(rows, learn_share):
    for r in rows:
        r["set"] = "test"
        if not r["image_file"]:
            r["set"] = "none"
    free = [r for r in rows if r["set"] == "test" and not r["in_sefaria"] and r["in_alper"] != "True"]
    for fame in ("famous", "known", "obscure"):
        group = sorted((r for r in free if r["fame"] == fame), key=lambda r: hashlib.sha1(r["id"].encode()).hexdigest())
        for r in group[: math.floor(len(group) * learn_share + 0.5)]:
            r["set"] = "learn"


def check(all_rows):
    """No image (by sha1) and no work id may be in both sets."""
    seen = {}
    for r in all_rows:
        if r["set"] not in ("learn", "test"):
            continue
        for key in (r["id"], r["sha1"]):
            other = seen.setdefault(key, r["set"])
            assert other == r["set"], f"{key} is in both learn and test"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--learn", type=float, default=0.3)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    all_rows = []
    for path in sorted(glob.glob(os.path.join(BENCH, "*.csv"))):
        rows, fields = load(path)
        if not a.check:
            assign(rows, a.learn)
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(rows)
        n = {s: sum(r["set"] == s for r in rows) for s in ("learn", "test", "none")}
        print(f"{os.path.basename(path)[:-4]:22} learn {n['learn']:3}  test {n['test']:3}  no image {n['none']}")
        all_rows += rows
    check(all_rows)
    print("total:", {s: sum(r["set"] == s for r in all_rows) for s in ("learn", "test", "none")}, "- no overlap")


if __name__ == "__main__":
    main()
