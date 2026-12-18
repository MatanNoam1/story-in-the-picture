"""Read a biblical painting: image + metadata in, a structured reading out.

One painting:
    python src/run/interpret.py one --image path.jpg --title "..." --painter "..." --year 1657 --model local
Many paintings (resumable, one JSON per run in results/runs/):
    python src/run/interpret.py batch --model local --cond meta --question closed --set test [--story sarah-hagar] [--limit 5]

Every model is reached through an OpenAI compatible chat endpoint, so only the URL and the key change:
a local model in Ollama, the open model on vLLM, and the closed models (Claude, Gemini, ChatGPT, Grok).
Keys are read from the environment or from `.env` in the repo root.

Conditions:
    meta    the image + title, painter and year (the reading the system is built for)
    nometa  the image only (to test memory: does the model know the work, and does the reading change)
Questions:
    open    the model names the story in its own words
    closed  the model picks the story from the list of the corpus stories (scored automatically)
"""
import argparse
import base64
import csv
import glob
import io
import json
import os
import re
import time
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
RUNS = os.path.join(ROOT, "results", "runs")

# shortcut: model ids are the defaults at the time of writing, override with --model-id when a provider renames them
MODELS = {
    "local":  {"url": "http://localhost:11434/v1", "id": "gemma4:e4b", "key": None},
    "vllm":   {"url": os.environ.get("VLLM_URL", "http://localhost:8000/v1"), "id": "Qwen/Qwen3-VL-8B-Instruct", "key": "VLLM_API_KEY"},
    "claude": {"url": "https://api.anthropic.com/v1", "id": "claude-sonnet-5-5", "key": "ANTHROPIC_API_KEY"},
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/openai", "id": "gemini-2.5-flash", "key": "GEMINI_API_KEY"},
    "openai": {"url": "https://api.openai.com/v1", "id": "gpt-5-mini", "key": "OPENAI_API_KEY"},
    "grok":   {"url": "https://api.x.ai/v1", "id": "grok-4", "key": "XAI_API_KEY"},
}

SYSTEM = """You are an art historian who reads biblical paintings.
Read the painting with Panofsky's three levels, and read level 3 as visual midrash (Jo Milgrom):
a biblical painting is an interpretation of the text, not an illustration of it.

Level 1, what is seen: the figures, objects, actions and gestures, each with where it is in the image.
Level 2, what is told: the biblical story, the moment in the story, and the verses.
Level 3, what the painter says: choices the painter made that add to the text, leave something out of it,
or decide something the text leaves open (who is in the scene and who is not, who is central and who is at
the edge, who is shown as responsible, which moment was chosen, the emotional tone). Every choice must rest
on something visible in the image and be tied to the text.

Only describe what is in the image. If you are not sure, say so. Answer with one JSON object and nothing else."""

SCHEMA = """{
  "recognized_work": {"known": true or false, "title": "...", "painter": "..."},
  "level1": [{"item": "...", "where": "..."}],
  "level2": {"story": "...", STORY_ID"moment": "...", "verses": "..."},
  "level3": [{"choice": "...", "visual_evidence": "...", "text_link": "..."}],
  "summary": "two or three sentences"
}"""


def load_env():
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def stories():
    return json.load(open(os.path.join(DATA, "stories.json"), encoding="utf-8"))


def image_data_url(path, max_side=1024):
    img = Image.open(path).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def build_prompt(meta, cond, question):
    lines = []
    if cond == "meta":
        lines.append("Metadata of the work:")
        for k in ("title", "painter", "year"):
            if meta.get(k):
                lines.append(f"- {k}: {meta[k]}")
        lines.append("")
    else:
        lines.append("No metadata is given. If you recognize this specific work, say so in recognized_work.\n")
    schema = SCHEMA
    if question == "closed":
        lines.append("The story is one of these (give its id in story_id, or \"other\"):")
        lines += [f"- {sid}: {s['name']}" for sid, s in stories().items()]
        lines.append("")
        schema = schema.replace("STORY_ID", '"story_id": "...", ')
    else:
        schema = schema.replace("STORY_ID", "")
    lines.append("Read the painting. Answer in this JSON form:")
    lines.append(schema)
    return "\n".join(lines)


def call(model, model_id, prompt, image_url, timeout=600):
    m = MODELS[model]
    headers = {"Content-Type": "application/json"}
    if m["key"]:
        key = os.environ.get(m["key"])
        if not key and model != "vllm":
            raise SystemExit(f"missing {m['key']} (environment or .env)")
        if key:
            headers["Authorization"] = f"Bearer {key}"
    body = {
        "model": model_id,
        "temperature": 0,
        "seed": 0,
        "max_tokens": 3000,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": image_url}},
                {"type": "text", "text": prompt},
            ]},
        ],
    }
    req = urllib.request.Request(m["url"].rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def parse(text):
    """The JSON object in the answer, or None. Models sometimes wrap it in a code fence."""
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def read_one(image, meta, model, model_id, cond, question):
    prompt = build_prompt(meta, cond, question)
    t = time.time()
    text = call(model, model_id, prompt, image_data_url(image))
    return {"model": model, "model_id": model_id, "cond": cond, "question": question, "prompt": prompt,
            "system": SYSTEM, "seconds": round(time.time() - t, 1), "answer": text, "parsed": parse(text),
            "time": time.strftime("%Y-%m-%dT%H:%M:%S")}


def works(set_name, story=None):
    for path in sorted(glob.glob(os.path.join(DATA, "benchmark", "*.csv"))):
        for r in csv.DictReader(open(path, encoding="utf-8-sig")):
            if r["set"] == set_name and r["image_file"] and (story is None or r["story"] == story):
                yield r


def meta_of(r):
    return {"title": r["painting_title"], "painter": r["painter"].replace("|", ", "), "year": r["year"]}


def batch(a, model_id):
    out_dir = os.path.join(RUNS, a.model, f"{a.cond}-{a.question}")
    os.makedirs(out_dir, exist_ok=True)
    todo = [r for r in works(a.set, a.story) if not os.path.exists(os.path.join(out_dir, r["id"] + ".json"))]
    todo = todo[: a.limit] if a.limit else todo
    print(f"{len(todo)} to run -> {os.path.relpath(out_dir, ROOT)}")
    for i, r in enumerate(todo, 1):
        image = os.path.join(DATA, "raw", r["story"], r["image_file"])
        try:
            run = read_one(image, meta_of(r), a.model, model_id, a.cond, a.question)
        except Exception as e:  # one failed call should not stop the batch; it is retried on the next run
            print(f"[{i}/{len(todo)}] {r['id']} FAILED: {e}")
            continue
        run["work_id"] = r["id"]
        with open(os.path.join(out_dir, r["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(run, f, ensure_ascii=False, indent=1)
        ok = "ok" if run["parsed"] else "NO JSON"
        print(f"[{i}/{len(todo)}] {r['id']} {run['seconds']}s {ok}")


def main():
    load_env()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    one = sub.add_parser("one")
    one.add_argument("--image", required=True)
    for k in ("title", "painter", "year"):
        one.add_argument("--" + k, default="")
    b = sub.add_parser("batch")
    b.add_argument("--set", default="test", choices=["test", "learn"])
    b.add_argument("--story")
    b.add_argument("--limit", type=int)
    for p in (one, b):
        p.add_argument("--model", default="local", choices=list(MODELS))
        p.add_argument("--model-id")
        p.add_argument("--cond", default="meta", choices=["meta", "nometa"])
        p.add_argument("--question", default="open", choices=["open", "closed"])
    a = ap.parse_args()
    model_id = a.model_id or MODELS[a.model]["id"]
    if a.cmd == "one":
        meta = {"title": a.title, "painter": a.painter, "year": a.year}
        run = read_one(a.image, meta, a.model, model_id, a.cond, a.question)
        print(json.dumps(run["parsed"] or run["answer"], ensure_ascii=False, indent=1))
        print(f"\n({run['seconds']}s, {model_id})")
    else:
        batch(a, model_id)


if __name__ == "__main__":
    main()
