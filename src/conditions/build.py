"""Build the prompt of one reading for each condition (requirements K1 to K6, P5).

A prompt is a system text and a list of parts, each ("text", str) or ("image", path). The order of the parts is
the same in every condition (K6): knowledge text, then examples, then the painting, then its metadata, then the
question. A condition only fills or empties the knowledge and example slots.

    C0    nothing
    C1    the glossary (knowledge/glossary/glossary.md)
    C2    passages retrieved from the story pages (knowledge/stories/*.md), by a description of the painting
    C3    annotated examples (knowledge/examples/*.json): image + ideal answer, from the learning set only
    C4    glossary + retrieved passages + examples + the reading protocol (knowledge/prompts/protocol.md)
    CTRL  irrelevant text (knowledge/control/control.md) cut to the length of the C4 knowledge text

Examples, "loso" (the main setting): only from other stories, so the model never sees an example of the story it is
tested on. "same": only from the same story (still from the learning set).
"""
import hashlib
import json
import math
import os
import re
from collections import Counter
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K = os.path.join(ROOT, "knowledge")
CONDITIONS = ["C0", "C1", "C2", "C3", "C4", "CTRL"]


def read(*path):
    return open(os.path.join(K, *path), encoding="utf-8").read().strip()


def words(text):
    return re.findall(r"[a-z]+", text.lower())


@lru_cache(None)
def passages():
    """Every '## ' section of every story page is one passage, labeled with its story page title."""
    out = []
    folder = os.path.join(K, "stories")
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        title = text.splitlines()[0].lstrip("# ").strip()
        for sec in re.split(r"\n(?=## )", text)[1:]:
            out.append(f"[{title}]\n{sec.strip()}")
    return out


def retrieve(query, k=4):
    """Keyword retrieval (tf-idf). shortcut: keyword only; the dense retriever of section 9.4 is the comparison to add."""
    docs = [Counter(words(p)) for p in passages()]
    df = Counter(w for d in docs for w in d)
    q = set(words(query))
    score = [sum(d[w] * math.log(len(docs) / df[w]) for w in q if w in d) / (1 + sum(d.values())) ** 0.5 for d in docs]
    best = sorted(range(len(docs)), key=lambda i: -score[i])[:k]
    return [passages()[i] for i in best]


@lru_cache(None)
def all_examples():
    folder = os.path.join(K, "examples")
    return [json.load(open(os.path.join(folder, n), encoding="utf-8")) for n in sorted(os.listdir(folder)) if n.endswith(".json")]


def examples_for(work, mode="loso", n=3):
    """n examples for this painting: from other stories (loso) or from its own story (same). The order is a hash of
    painting and example ids, so each painting gets its own fixed set, and in loso no two examples share a story."""
    pool = [e for e in all_examples() if (e["story"] != work["story"]) == (mode == "loso")]
    pool.sort(key=lambda e: hashlib.sha1((work["id"] + e["id"]).encode()).hexdigest())
    picked, used = [], set()
    for e in pool:
        if mode == "loso" and e["story"] in used:
            continue
        picked.append(e)
        used.add(e["story"])
        if len(picked) == n:
            break
    return picked


def example_text(e):
    ans = {k: v for k, v in e["answer"].items()}
    return f"Example answer for the painting above:\n{json.dumps(ans, ensure_ascii=False, indent=1)}"


def control_text(length):
    body = read("control", "control.md").split("\n", 2)[2]  # drop the heading and the note under it
    text = body
    while len(text) < length:
        text += "\n\n" + body
    return text[:length].rsplit(" ", 1)[0]


def check_no_leak(work, examples, learn_ids):
    """P5: the tested painting is never in its own context, and every example comes from the learning set."""
    for e in examples:
        assert e["id"] != work["id"], f"{work['id']} is its own example"
        assert e["id"] in learn_ids, f"example {e['id']} is not in the learning set"


def build(work, condition, info, question, stories, description="", learn_ids=(), examples_mode="loso", n_examples=3):
    """work: a corpus row with an image_path. info: meta | nometa. question: open | closed. description: a first-pass description of
    the painting, used as the retrieval query in C2, C4 and CTRL."""
    assert condition in CONDITIONS, condition
    system = read("prompts", "system.md")
    knowledge, examples = [], []

    if condition in ("C2", "C4", "CTRL"):
        query = description + (" " + work["painting_title"] if info == "meta" else "")
        retrieved = "Background on biblical stories (retrieved):\n\n" + "\n\n".join(retrieve(query))
    if condition in ("C3", "C4"):
        examples = examples_for(work, examples_mode, n_examples)
        check_no_leak(work, examples, set(learn_ids))

    if condition == "C1":
        knowledge = [read("glossary", "glossary.md")]
    elif condition == "C2":
        knowledge = [retrieved]
    elif condition in ("C4", "CTRL"):
        c4 = [read("glossary", "glossary.md"), retrieved, read("prompts", "protocol.md")]
        if condition == "C4":
            knowledge = c4
        else:
            c4_examples = examples_for(work, examples_mode, n_examples)
            length = sum(len(t) for t in c4) + sum(len(example_text(e)) for e in c4_examples)
            knowledge = ["Background notes:\n\n" + control_text(length)]

    parts = [("text", t) for t in knowledge]
    for e in examples:
        parts += [("image", os.path.join(ROOT, "data", "raw", e["story"], e["image_file"])), ("text", example_text(e))]
    parts.append(("text", "The painting to read:"))
    parts.append(("image", work["image_path"]))
    if info == "meta":
        meta = {"title": work["painting_title"], "painter": work["painter"].replace("|", ", "), "year": work["year"]}
        parts.append(("text", "Metadata of the work:\n" + "\n".join(f"- {k}: {v}" for k, v in meta.items() if v)))
    else:
        parts.append(("text", "No metadata is given."))
    q = read("prompts", f"question-{question}.md")
    if question == "closed":
        q = q.replace("{STORY_LIST}", "\n".join(f"- {sid}: {s['name']}" for sid, s in stories.items()))
    parts.append(("text", q))
    return system, parts


DESCRIBE = "Describe what you see in this painting: the figures, objects, gestures and setting, each with where it is. Do not name the story. Plain text, at most 120 words."
