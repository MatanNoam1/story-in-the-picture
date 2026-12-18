"""Write the answer key of every test work to data/answer-keys/<story>.csv (requirement D8).

    python src/build_answer_keys.py

Levels 1 and 2 of the key come from the corpus: story, moment (the Iconclass text of the work) and verses.
The expert reading (level 3) exists only for works on a Sefaria "Art as Midrash" sheet. The script copies the
sheet link into `expert_source` and leaves `expert_reading` empty: it is filled by hand from the sheet.
Running the script again keeps any expert reading already written.
"""
import csv
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = os.path.join(ROOT, "data", "answer-keys")
FIELDS = ["id", "story", "story_name", "moment", "verses", "painting_title", "painter", "year",
          "grayscale", "expert_source", "expert_reading"]


def main():
    names = {k: v["name"] for k, v in json.load(open(os.path.join(ROOT, "data", "stories.json"), encoding="utf-8")).items()}
    os.makedirs(KEYS, exist_ok=True)
    total = expert = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "benchmark", "*.csv"))):
        rows = [r for r in csv.DictReader(open(path, encoding="utf-8-sig")) if r["set"] == "test"]
        out = os.path.join(KEYS, os.path.basename(path))
        old = {}
        if os.path.exists(out):
            old = {r["id"]: r["expert_reading"] for r in csv.DictReader(open(out, encoding="utf-8-sig"))}
        with open(out, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            for r in rows:
                w.writerow({
                    "id": r["id"], "story": r["story"], "story_name": names[r["story"]],
                    "moment": r["moment"], "verses": r["verses"], "painting_title": r["painting_title"],
                    "painter": r["painter"], "year": r["year"],
                    "grayscale": "grayscale" in r["flags"],
                    "expert_source": r["in_sefaria"], "expert_reading": old.get(r["id"], ""),
                })
        total += len(rows)
        expert += sum(bool(r["in_sefaria"]) for r in rows)
        print(f"{os.path.basename(path)[:-4]:22} {len(rows):3} works, {sum(bool(r['in_sefaria']) for r in rows)} with an expert source")
    print(f"total {total} test works, {expert} with an expert source (expert_reading to fill by hand)")


if __name__ == "__main__":
    main()
