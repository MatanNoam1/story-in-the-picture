"""Score the runs in results/runs/ against the corpus, and write results/summary.md.

    python src/eval/score.py

Per model, condition (C0 to C4, CTRL), info (meta / nometa) and question, split by fame (famous / known / obscure):
- story: share of closed questions where story_id is the right story (level 2, automatic).
  Open answers are left to the judge.
- recognized: share of answers where the model says it knows the specific work.
- painter: share of answers that name the right painter. With info nometa the painter is not given,
  so this measures memory of the work itself (the known vs unknown question).
- seconds: mean time per reading.
"""
import csv
import glob
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def corpus():
    rows = {}
    for path in glob.glob(os.path.join(ROOT, "data", "benchmark", "*.csv")):
        for r in csv.DictReader(open(path, encoding="utf-8-sig")):
            rows[r["id"]] = r
    return rows


def painter_hit(actual, said):
    # shortcut: matches on the last word of any listed painter name, so "Rubens" matches "Peter Paul Rubens";
    # misses spelling variants (Rembrandt van Rijn vs Rembrandt Harmenszoon). Fine for a first count.
    said = (said or "").lower()
    return any(name.split()[-1].lower() in said for name in actual.split("|") if name.strip())


def main():
    works = corpus()
    groups = defaultdict(list)
    for path in glob.glob(os.path.join(ROOT, "results", "runs", "*", "*", "*.json")):
        run = json.load(open(path, encoding="utf-8"))
        w = works[run["work_id"]]
        p = run["parsed"] or {}
        rec = p.get("recognized_work") or {}
        lvl2 = p.get("level2") or {}
        row = {
            "parsed": bool(run["parsed"]),
            "story": (lvl2.get("story_id") == w["story"]) if run["question"] == "closed" else None,
            "recognized": rec.get("known") is True,
            "painter": painter_hit(w["painter"], rec.get("painter")),
            "seconds": run["seconds"],
        }
        for fame in (w["fame"], "all"):
            groups[(run["model_id"], run["condition"], run["info"], run["question"], fame)].append(row)

    def pct(rows, k):
        vals = [r[k] for r in rows if r[k] is not None]
        return f"{100 * sum(vals) / len(vals):.0f}%" if vals else "-"

    lines = ["| model | condition | info | question | fame | n | JSON ok | story | recognized | painter | seconds |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in sorted(groups):
        rows = groups[key]
        sec = sum(r["seconds"] for r in rows) / len(rows)
        lines.append("| " + " | ".join(key) + f" | {len(rows)} | {pct(rows, 'parsed')} | {pct(rows, 'story')} | "
                     f"{pct(rows, 'recognized')} | {pct(rows, 'painter')} | {sec:.0f} |")
    out = "\n".join(lines)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "summary.md"), "w", encoding="utf-8") as f:
        f.write("# Results so far\n\nWritten by `src/eval/score.py`. Do not edit by hand.\n\n" + out + "\n")
    print(out)


if __name__ == "__main__":
    main()
