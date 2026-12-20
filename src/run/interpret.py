"""Read a biblical painting: image + metadata in, a structured reading out.

One painting:
    python src/run/interpret.py one --image path.jpg --title "..." --painter "..." --year 1657 --model vllm --condition C4
Many paintings (resumable, one JSON per run in results/runs/):
    python src/run/interpret.py batch --model vllm --condition C0 --info meta --question closed [--story sarah-hagar] [--limit 5]
Check the prompts without calling a model:
    python src/run/interpret.py batch --condition C4 --dry-run

Every model is reached through an OpenAI compatible chat endpoint, so only the URL and the key change:
the open model on vLLM (the cluster), a local model in Ollama, and the closed models (Claude, Gemini, ChatGPT, Grok).
Keys are read from the environment or from `.env` in the repo root.

--condition  C0 | C1 | C2 | C3 | C4 | CTRL   the knowledge in the context (src/conditions/build.py)
--info       meta: title, painter and year are given | nometa: the image only (memory test)
--question   open: the model names the story | closed: it picks from the corpus stories (scored automatically)
"""
import argparse
import base64
import csv
import glob
import io
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src", "conditions"))
from build import CONDITIONS, DESCRIBE, build  # noqa: E402

DATA = os.path.join(ROOT, "data")
RUNS = os.path.join(ROOT, "results", "runs")

# shortcut: model ids are the defaults at the time of writing, override with --model-id when a provider renames them
MODELS = {
    # the url of vllm and judge is read at call time, so a value in .env is used ("$NAME|default")
    "vllm":   {"url": "$VLLM_URL|http://localhost:8000/v1", "id": "Qwen/Qwen3-VL-8B-Instruct", "key": "VLLM_API_KEY"},
    # M4: the judge is an open model of another family on the cluster; shortcut: default id until the pilot picks it
    "judge":  {"url": "$JUDGE_URL|http://localhost:8001/v1", "id": "OpenGVLab/InternVL3-14B", "key": "VLLM_API_KEY"},
    "local":  {"url": "http://localhost:11434/v1", "id": "gemma4:e4b", "key": None},
    "claude": {"url": "https://api.anthropic.com/v1", "id": "claude-sonnet-5-5", "key": "ANTHROPIC_API_KEY"},
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/openai", "id": "gemini-2.5-flash", "key": "GEMINI_API_KEY"},
    "openai": {"url": "https://api.openai.com/v1", "id": "gpt-5-mini", "key": "OPENAI_API_KEY"},
    "grok":   {"url": "https://api.x.ai/v1", "id": "grok-4", "key": "XAI_API_KEY"},
}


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


def call(model, model_id, system, parts, timeout=600, max_tokens=3000):
    m = MODELS[model]
    url = m["url"]
    if url.startswith("$"):
        name, default = url[1:].split("|", 1)
        url = os.environ.get(name, default)
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(m["key"]) if m["key"] else None
    if m["key"] and not key and model not in ("vllm", "judge"):
        raise SystemExit(f"missing {m['key']} (environment or .env)")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    content = [{"type": "image_url", "image_url": {"url": image_data_url(v)}} if kind == "image" else {"type": "text", "text": v}
               for kind, v in parts]
    body = {"model": model_id, "temperature": 0, "seed": 0, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}
    req = urllib.request.Request(url.rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def parse(text):
    """The last JSON object in the answer, or None. C4 writes its reasoning first, so take the object at the end."""
    for m in reversed(list(re.finditer(r"\{", text or ""))):
        try:
            return json.loads(text[m.start(): text.rindex("}") + 1])
        except json.JSONDecodeError:
            continue
    return None


def corpus():
    return [r for f in sorted(glob.glob(os.path.join(DATA, "benchmark", "*.csv"))) for r in csv.DictReader(open(f, encoding="utf-8-sig"))]


def description(work, model, model_id, info, dry):
    """First pass for retrieval (C2, C4, CTRL): the model describes the painting. Cached per model and work."""
    if dry:
        return work["painting_title"]  # no model call in a dry run; the title stands in as the query
    path = os.path.join(ROOT, "results", "descriptions", model, work["id"] + ".txt")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        text = call(model, model_id, "You are looking at a painting.", [("image", work["image_path"]), ("text", DESCRIBE)])
        open(path, "w", encoding="utf-8").write(text)
    return open(path, encoding="utf-8").read()


def read_one(work, a, model_id, learn_ids, dry=False):
    desc = description(work, a.model, model_id, a.info, dry) if a.condition in ("C2", "C4", "CTRL") else ""
    system, parts = build(work, a.condition, a.info, a.question, stories(), desc, learn_ids, a.examples)
    run = {"work_id": work["id"], "model": a.model, "model_id": model_id, "condition": a.condition, "info": a.info,
           "question": a.question, "examples": a.examples, "system": system,
           "prompt": [[k, os.path.relpath(v, ROOT) if k == "image" else v] for k, v in parts],
           "description": desc, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if dry:
        return run
    t = time.time()
    run["answer"] = call(a.model, model_id, system, parts)
    run["seconds"] = round(time.time() - t, 1)
    run["parsed"] = parse(run["answer"])
    return run


def batch(a, model_id):
    rows = corpus()
    learn_ids = {r["id"] for r in rows if r["set"] == "learn"}
    todo = [dict(r, image_path=os.path.join(DATA, "raw", r["story"], r["image_file"])) for r in rows
            if r["set"] == a.set and r["image_file"] and (a.story is None or r["story"] == a.story)]
    name = f"{a.condition}-{a.info}-{a.question}" + ("-same" if a.examples == "same" else "")
    out_dir = os.path.join(ROOT, "results", "prompt-check" if a.dry_run else "runs", a.model, name)
    os.makedirs(out_dir, exist_ok=True)
    if not a.dry_run:
        todo = [r for r in todo if not os.path.exists(os.path.join(out_dir, r["id"] + ".json"))]
    todo = todo[: a.limit] if a.limit else todo
    print(f"{len(todo)} to {'build' if a.dry_run else 'run'} -> {os.path.relpath(out_dir, ROOT)}")

    def one(i, r):
        try:
            run = read_one(r, a, model_id, learn_ids, a.dry_run)
        except AssertionError:
            raise  # a leak check failed: stop the batch
        except Exception as e:  # one failed call should not stop the batch; it is retried on the next run
            print(f"[{i}/{len(todo)}] {r['id']} FAILED: {e}", flush=True)
            return
        with open(os.path.join(out_dir, r["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(run, f, ensure_ascii=False, indent=1)
        if a.dry_run:
            chars = sum(len(v) for k, v in run["prompt"] if k == "text")
            print(f"[{i}/{len(todo)}] {r['id']} {chars} chars, {sum(k == 'image' for k, _ in run['prompt'])} images", flush=True)
        else:
            print(f"[{i}/{len(todo)}] {r['id']} {run['seconds']}s {'ok' if run['parsed'] else 'NO JSON'}", flush=True)

    # vLLM batches parallel requests on the GPU, so a few workers cut the run time by about that factor
    with ThreadPoolExecutor(max(1, a.workers)) as pool:
        for f in [pool.submit(one, i, r) for i, r in enumerate(todo, 1)]:
            f.result()  # re-raises a leak check failure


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
    b.add_argument("--workers", type=int, default=int(os.environ.get("WORKERS", 1)), help="parallel calls")
    b.add_argument("--dry-run", action="store_true", help="build and save the prompts, call no model")
    for p in (one, b):
        p.add_argument("--model", default="vllm", choices=list(MODELS))
        p.add_argument("--model-id")
        p.add_argument("--condition", default="C0", choices=CONDITIONS)
        p.add_argument("--info", default="meta", choices=["meta", "nometa"])
        p.add_argument("--question", default="open", choices=["open", "closed"])
        p.add_argument("--examples", default="loso", choices=["loso", "same"])
    a = ap.parse_args()
    model_id = a.model_id or MODELS[a.model]["id"]
    if a.cmd == "one":
        work = {"id": "one", "story": "", "image_path": a.image, "painting_title": a.title, "painter": a.painter, "year": a.year}
        learn_ids = {r["id"] for r in corpus() if r["set"] == "learn"}
        run = read_one(work, a, model_id, learn_ids)
        print(json.dumps(run["parsed"] or run["answer"], ensure_ascii=False, indent=1))
        print(f"\n({run['seconds']}s, {model_id}, {a.condition})")
    else:
        batch(a, model_id)


if __name__ == "__main__":
    main()
