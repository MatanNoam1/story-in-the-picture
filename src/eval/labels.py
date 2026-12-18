"""Manual labels to check the judge (requirement E3).

    python src/eval/labels.py sample [--per 20] [--stories a,b,c]   # write results/labels/sheet.csv
    python src/eval/labels.py agree                                 # kappa: A vs B, A vs judge, B vs judge

sample: 20 judged readings from each of the six conditions (open and closed mixed), drawn with a fixed seed,
written once to results/labels/sheet.csv. Copy it to sheet-A.csv and sheet-B.csv; each annotator fills the
empty columns in their own copy without seeing the other copy or the judge. Each annotator grades the first
level3 choice of the reading with the same rubric the judge uses (knowledge/rubric/judge.md).
agree: quadratic weighted Cohen kappa per criterion with a 95% bootstrap interval. The judge counts as
reliable at kappa 0.61 or more (section 9.2).
"""
import argparse
import csv
import glob
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.path.join(ROOT, "results", "labels")
FIELDS = ["central_listed", "invented_central", "story_correct", "moment_correct", "choice", "grounding", "expert"]


def judge_values(j):
    l1, l2 = j.get("level1") or {}, j.get("level2") or {}
    c = (j.get("level3") or [{}])[0]
    vals = {"central_listed": l1.get("central_listed"), "invented_central": l1.get("invented_central"),
            "story_correct": l2.get("story_correct"), "moment_correct": l2.get("moment_correct"),
            "choice": c.get("choice"), "grounding": c.get("grounding"), "expert": c.get("expert")}
    return {k: int(v) if isinstance(v, bool) else v for k, v in vals.items()}


def sample(per, stories):
    out = os.path.join(DIR, "sheet.csv")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: the sample is drawn once. Delete it to draw again.")
    by_cond = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "results", "judged", "*", "*", "*", "*.json"))):
        rel = os.path.relpath(path, os.path.join(ROOT, "results", "judged"))
        judge, model, run_name, _ = rel.split(os.sep)
        j = json.load(open(path, encoding="utf-8"))
        run = json.load(open(os.path.join(ROOT, "results", "runs", model, run_name, j["work_id"] + ".json"), encoding="utf-8"))
        if not j.get("parsed") or (stories and run["work_id"].rsplit("-", 1)[0] not in stories):
            continue
        by_cond.setdefault(run["condition"], []).append((rel, run, j))
    rng = random.Random(0)
    rows = []
    for cond in sorted(by_cond):
        items = by_cond[cond]
        for rel, run, j in rng.sample(items, min(per, len(items))):
            reading = {k: v for k, v in run["parsed"].items() if k != "recognized_work"}
            rows.append({"item": rel, "work_id": run["work_id"],
                         "image": next(v for k, v in run["prompt"][::-1] if k == "image"),
                         "reading": json.dumps(reading, ensure_ascii=False), **{f: "" for f in FIELDS}})
    rng.shuffle(rows)  # the condition is not visible and the order does not group it
    os.makedirs(DIR, exist_ok=True)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item", "work_id", "image", "reading", *FIELDS])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} readings -> {os.path.relpath(out, ROOT)}  ({', '.join(f'{c}: {min(per, len(v))}' for c, v in sorted(by_cond.items()))})")


def kappa(x, y, cats):
    """Quadratic weighted Cohen kappa."""
    n, k = len(x), len(cats)
    idx = {c: i for i, c in enumerate(cats)}
    obs = [[0] * k for _ in range(k)]
    for a, b in zip(x, y):
        obs[idx[a]][idx[b]] += 1
    ra = [sum(r) for r in obs]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    w = lambda i, j: ((i - j) / (k - 1)) ** 2 if k > 1 else 0
    o = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k)) / n
    e = sum(w(i, j) * ra[i] * cb[j] for i in range(k) for j in range(k)) / n ** 2
    return 1.0 if e == 0 else 1 - o / e


def kappa_ci(x, y, cats, reps=2000):
    rng = random.Random(0)
    n = len(x)
    boot = []
    for _ in range(reps):
        s = [rng.randrange(n) for _ in range(n)]
        boot.append(kappa([x[i] for i in s], [y[i] for i in s], cats))
    boot.sort()
    return kappa(x, y, cats), boot[int(0.025 * reps)], boot[int(0.975 * reps)]


def load(name):
    path = os.path.join(DIR, name)
    return {r["item"]: r for r in csv.DictReader(open(path, encoding="utf-8-sig"))} if os.path.exists(path) else None


def agree():
    a, b = load("sheet-A.csv"), load("sheet-B.csv")
    if not a:
        raise SystemExit("results/labels/sheet-A.csv is missing")
    judge = {item: judge_values(json.load(open(os.path.join(ROOT, "results", "judged", item), encoding="utf-8"))["parsed"]) for item in a}
    pairs = [("A", "B", a, b), ("A", "judge", a, None), ("B", "judge", b, None)]
    print("| criterion | pair | n | kappa | 95% CI |\n|---|---|---|---|---|")
    for f in FIELDS:
        cats = [0, 1] if f in FIELDS[:4] else [0, 1, 2]
        for n1, n2, s1, s2 in pairs:
            if s1 is None:
                continue
            xs, ys = [], []
            for item, r in s1.items():
                v1 = r[f].strip()
                v2 = (s2[item][f].strip() if s2 else judge[item][f])
                if v1 != "" and v2 not in ("", None):
                    xs.append(int(v1))
                    ys.append(int(v2))
            if len(xs) >= 5:
                k, lo, hi = kappa_ci(xs, ys, cats)
                print(f"| {f} | {n1} vs {n2} | {len(xs)} | {k:.2f} | {lo:.2f} to {hi:.2f} |")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--per", type=int, default=20)
    s.add_argument("--stories", default="", help="comma separated story ids, e.g. the hackathon stories")
    sub.add_parser("agree")
    a = ap.parse_args()
    if a.cmd == "sample":
        sample(a.per, {x for x in a.stories.split(",") if x})
    else:
        agree()


if __name__ == "__main__":
    sys.exit(main())
