"""Grade the readings in results/runs/ with a judge model and the frozen rubric (requirements E2, E4, M4).

    python src/eval/judge.py --dry-run                 # build the judge prompts, call no model
    python src/eval/judge.py --model judge [--limit 5]  # judge every test reading not judged yet (resumable)

The judge sees the painting, the biblical text (the "The text" section of the story page), the answer key of the
painting and the reading itself. It never sees the condition, the model or the prompt that produced the reading
(blind grading). The rubric is knowledge/rubric/judge.md; freeze it in git before the main run (E2).
One JSON per reading goes to results/judged/<judge>/<model>/<run>/<id>.json. score.py reads them.
"""
import argparse
import csv
import glob
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src", "run"))
from interpret import MODELS, call, load_env, parse  # noqa: E402

RUBRIC = os.path.join(ROOT, "knowledge", "rubric", "judge.md")


def keys():
    out = {}
    for path in glob.glob(os.path.join(ROOT, "data", "answer-keys", "*.csv")):
        for r in csv.DictReader(open(path, encoding="utf-8-sig")):
            out[r["id"]] = r
    return out


def story_text(story):
    page = open(os.path.join(ROOT, "knowledge", "stories", story + ".md"), encoding="utf-8").read()
    m = re.search(r"^## The text\n(.*?)(?=^## )", page, re.S | re.M)
    return (m.group(1) if m else page).strip()


def reading_for_judge(parsed):
    """The reading without recognized_work: the judge grades the interpretation, not the memory answer."""
    return json.dumps({k: v for k, v in parsed.items() if k != "recognized_work"}, ensure_ascii=False, indent=1)


def prompt(run, key):
    text = open(RUBRIC, encoding="utf-8").read()
    fill = {"{STORY_TEXT}": story_text(key["story"]), "{KEY_STORY}": key["story_name"], "{KEY_MOMENT}": key["moment"],
            "{KEY_VERSES}": key["verses"] or "-", "{KEY_EXPERT}": key["expert_reading"] or "none for this painting",
            "{READING}": reading_for_judge(run["parsed"])}
    for k, v in fill.items():
        text = text.replace(k, v)
    image = next(v for k, v in run["prompt"][::-1] if k == "image")  # the last image is the painting being read
    return [("image", os.path.join(ROOT, image)), ("text", text)]


def level3_pass(j):
    """Section 9.2: level 2 right, and at least one choice with choice 2, grounding 2 and expert at least 1."""
    l2 = j.get("level2") or {}
    if not (l2.get("story_correct") and l2.get("moment_correct")):
        return False
    return any(isinstance(c, dict) and c.get("choice") == 2 and c.get("grounding") == 2 and (c.get("expert") or 0) >= 1 for c in j.get("level3") or [])


def main():
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="judge", choices=list(MODELS))
    ap.add_argument("--model-id")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=int(os.environ.get("WORKERS", 1)), help="parallel calls")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    model_id = a.model_id or MODELS[a.model]["id"]
    judge_dir = re.sub(r"[^A-Za-z0-9._-]", "_", model_id)
    k = keys()
    todo = []
    for path in sorted(glob.glob(os.path.join(ROOT, "results", "runs", "*", "*", "*.json"))):
        run = json.load(open(path, encoding="utf-8"))
        if run["work_id"] not in k or not run.get("parsed"):
            continue  # learning-set runs have no key; an answer with no JSON already counts as a failure in score.py
        rel = os.path.relpath(path, os.path.join(ROOT, "results", "runs"))
        out = os.path.join(ROOT, "results", "judge-check" if a.dry_run else "judged", judge_dir, rel)
        if a.dry_run or not os.path.exists(out):
            todo.append((run, out))
    todo = todo[: a.limit] if a.limit else todo
    print(f"{len(todo)} readings to {'build' if a.dry_run else 'judge'} with {model_id}")
    def one(i, run, out):
        parts = prompt(run, k[run["work_id"]])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        rec = {"work_id": run["work_id"], "judge": model_id, "prompt": [[t, os.path.relpath(v, ROOT) if t == "image" else v] for t, v in parts]}
        if not a.dry_run:
            try:
                rec["answer"] = call(a.model, model_id, "You are a strict, careful grader.", parts, max_tokens=1500)
            except Exception as e:  # retried on the next run
                print(f"[{i}/{len(todo)}] {run['work_id']} FAILED: {e}", flush=True)
                return
            rec["parsed"] = parse(rec["answer"])
        json.dump(rec, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"[{i}/{len(todo)}] {run['work_id']} " + ("built" if a.dry_run else ("ok" if rec["parsed"] else "NO JSON")), flush=True)

    with ThreadPoolExecutor(max(1, a.workers)) as pool:
        for f in [pool.submit(one, i, run, out) for i, (run, out) in enumerate(todo, 1)]:
            f.result()


if __name__ == "__main__":
    main()
