"""Score the runs in results/runs/ against the corpus, and write results/summary.md.

    python src/eval/score.py

Per model, condition (C0 to C4, CTRL), info (meta / nometa) and question, split by fame (famous / known / obscure):
- story: share of closed questions where story_id is the right story (level 2, automatic).
  Open answers are left to the judge.
- recognized: share of answers where the model says it knows the specific work.
- painter: share of answers that name the right painter. With info nometa the painter is not given,
  so this measures memory of the work itself (the known vs unknown question).
- seconds: mean time per reading.
With judge files in results/judged/ (src/eval/judge.py) it also reports, per group:
- L1: central figures listed and nothing central invented. L2: story and moment right. L3: the rule of section 9.2.
- halluc: share of concrete visual claims the image does not show (E4).
- F1: macro-F1 of the story over closed questions (E1).
And the paired test of the hypothesis (section 9.2): L3 in C4 against C0 and against CTRL, McNemar exact test
with Holm correction, per model, info and question. The mixed-effects regression is left to the analysis notebook.
"""
import csv
import glob
import json
import math
import os
from collections import defaultdict

from judge import level3_pass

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


def judged(rel):
    """The judge file of a run, from the first judge folder that has it, or None."""
    for path in sorted(glob.glob(os.path.join(ROOT, "results", "judged", "*", rel))):
        j = json.load(open(path, encoding="utf-8")).get("parsed")
        if j:
            return j
    return None


def macro_f1(pairs):
    """pairs: (true story, predicted story) for closed questions."""
    labels = {t for t, _ in pairs}
    f1 = []
    for c in labels:
        tp = sum(t == c and p == c for t, p in pairs)
        fp = sum(t != c and p == c for t, p in pairs)
        fn = sum(t == c and p != c for t, p in pairs)
        f1.append(2 * tp / (2 * tp + fp + fn) if tp else 0.0)
    return sum(f1) / len(f1) if f1 else None


def mcnemar(a, b):
    """Exact two-sided McNemar p value from paired booleans."""
    n01 = sum(x and not y for x, y in zip(a, b))
    n10 = sum(y and not x for x, y in zip(a, b))
    n = n01 + n10
    if n == 0:
        return 1.0
    k = min(n01, n10)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = running
    return out


def obj(x):
    """A field the model was asked to write as an object; any other shape counts as empty (a failed item)."""
    return x if isinstance(x, dict) else {}


def main():
    works = corpus()
    groups = defaultdict(list)
    paired = defaultdict(dict)  # (model_id, info, question) -> condition -> {work_id: L3}
    for path in glob.glob(os.path.join(ROOT, "results", "runs", "*", "*", "*.json")):
        run = json.load(open(path, encoding="utf-8"))
        j = judged(os.path.relpath(path, os.path.join(ROOT, "results", "runs")))
        w = works[run["work_id"]]
        p = run["parsed"] or {}
        rec, lvl2 = obj(p.get("recognized_work")), obj(p.get("level2"))
        row = {
            "parsed": bool(run["parsed"]),
            "story": (lvl2.get("story_id") == w["story"]) if run["question"] == "closed" else None,
            "recognized": rec.get("known") is True,
            "painter": painter_hit(w["painter"], rec.get("painter")),
            "seconds": run["seconds"],
            "pair": (w["story"], lvl2.get("story_id")) if run["question"] == "closed" else None,
            "L1": None, "L2": None, "L3": None, "claims": 0, "unsupported": 0,
        }
        if j:
            l1, l2 = obj(j.get("level1")), obj(j.get("level2"))
            row.update(L1=bool(l1.get("central_listed")) and not l1.get("invented_central"),
                       L2=bool(l2.get("story_correct") and l2.get("moment_correct")), L3=level3_pass(j),
                       claims=int(l1.get("claims") or 0), unsupported=int(l1.get("unsupported") or 0))
        elif not run["parsed"]:
            row.update(L1=False, L2=False, L3=False)  # no JSON counts as a failed reading
        if row["L3"] is not None and not run.get("examples") == "same":
            paired[(run["model_id"], run["info"], run["question"])].setdefault(run["condition"], {})[run["work_id"]] = row["L3"]
        for fame in (w["fame"], "all"):
            groups[(run["model_id"], run["condition"], run["info"], run["question"], fame)].append(row)

    def pct(rows, k):
        vals = [r[k] for r in rows if r[k] is not None]
        return f"{100 * sum(vals) / len(vals):.0f}%" if vals else "-"

    lines = ["| model | condition | info | question | fame | n | JSON ok | story | F1 | recognized | painter | L1 | L2 | L3 | halluc | seconds |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in sorted(groups):
        rows = groups[key]
        sec = sum(r["seconds"] for r in rows) / len(rows)
        f1 = macro_f1([r["pair"] for r in rows if r["pair"]])
        claims = sum(r["claims"] for r in rows)
        hal = f"{100 * sum(r['unsupported'] for r in rows) / claims:.0f}%" if claims else "-"
        lines.append("| " + " | ".join(key) + f" | {len(rows)} | {pct(rows, 'parsed')} | {pct(rows, 'story')} | "
                     f"{'-' if f1 is None else f'{f1:.2f}'} | {pct(rows, 'recognized')} | {pct(rows, 'painter')} | "
                     f"{pct(rows, 'L1')} | {pct(rows, 'L2')} | {pct(rows, 'L3')} | {hal} | {sec:.0f} |")
    tests = []
    for key, by_cond in sorted(paired.items()):
        for other in ("C0", "CTRL"):
            if "C4" in by_cond and other in by_cond:
                ids = sorted(set(by_cond["C4"]) & set(by_cond[other]))
                if ids:
                    a = [by_cond["C4"][i] for i in ids]
                    b = [by_cond[other][i] for i in ids]
                    tests.append([*key, other, len(ids), sum(a) / len(ids), sum(b) / len(ids), mcnemar(a, b)])
    for t, p in zip(tests, holm([t[-1] for t in tests])):
        t.append(p)
    if tests:
        lines += ["", "L3 in C4 against C0 and CTRL (paired, McNemar exact, Holm across all rows)", "",
                  "| model | info | question | against | n | C4 | other | p | p Holm |", "|---|---|---|---|---|---|---|---|---|"]
        lines += [f"| {m} | {i} | {q} | {o} | {n} | {x:.0%} | {y:.0%} | {p:.3f} | {ph:.3f} |" for m, i, q, o, n, x, y, p, ph in tests]
    out = "\n".join(lines)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "summary.md"), "w", encoding="utf-8") as f:
        f.write("# Results so far\n\nWritten by `src/eval/score.py`. Do not edit by hand.\n\n" + out + "\n")
    print(out)


if __name__ == "__main__":
    main()
