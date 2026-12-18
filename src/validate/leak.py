"""Check that the knowledge base says nothing about test works (D4, K2, P5).

    python src/validate/leak.py

Fails if a knowledge file (glossary, story pages, prompts, control text, example answers) names the painter of a
test work, or if an example is not from the learning set. Run before every batch.
"""
import csv
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKIP = {"unknown", "master", "school", "workshop", "elder", "younger", "anonymous"}


def main():
    rows = [r for f in glob.glob(os.path.join(ROOT, "data", "benchmark", "*.csv")) for r in csv.DictReader(open(f, encoding="utf-8-sig"))]
    test = [r for r in rows if r["set"] == "test"]
    learn = {r["id"] for r in rows if r["set"] == "learn"}
    problems = []

    texts = {}
    for path in glob.glob(os.path.join(ROOT, "knowledge", "**", "*.*"), recursive=True):
        if path.endswith((".md", ".json")):
            texts[os.path.relpath(path, ROOT)] = open(path, encoding="utf-8").read()
            if path.endswith(".json") and os.sep + "examples" + os.sep in path:
                e = json.loads(texts[os.path.relpath(path, ROOT)])
                if e["id"] not in learn:
                    problems.append(f"{path}: example {e['id']} is not in the learning set")
                texts[os.path.relpath(path, ROOT)] = json.dumps(e["answer"])  # metadata of the example itself is allowed

    # Full painter names only: surnames alone hit ordinary words (More, Brown, Court, Goes), and most titles are just
    # the name of the story. Commentary on a specific work names its painter, so the painter is the signal.
    needles = {name.strip().lower() for r in test for name in r["painter"].split("|")
               if name.strip() and name.strip().lower() not in SKIP}
    for rel, text in texts.items():
        low = text.lower()
        for n in needles:
            if re.search(r"\b" + re.escape(n) + r"\b", low):
                problems.append(f"{rel}: mentions '{n}' (a test work or its painter)")

    for p in problems:
        print(p)
    print(f"{len(texts)} knowledge files, {len(test)} test works checked: {'FAIL' if problems else 'ok'}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
