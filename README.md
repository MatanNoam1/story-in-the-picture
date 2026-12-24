# The Story in the Picture

Can an open vision-language model read a biblical painting the way an art historian does: not only which story, but what the painter says about it? A research capstone project, Information Systems Engineering, Ben-Gurion University of the Negev, 2026 to 2027.

Team: Matan Noam, Or Cohen. Supervisors: Prof. Mark Last, Dr. Armin Shmilovici.

## Idea

Biblical paintings are commentary, not illustration. Jo Milgrom calls this "visual midrash": composition, color, symbols and spatial relations are a narrative language. A prior student project (Alper) showed that a vision-language model can decode that language on 46 paintings of Bathsheba and of Sarah and Hagar, using closed models and no held-out test set.

We extend that idea into a reproducible study. We take an open vision-language model served with vLLM on a university GPU and give it, in context only, what an art historian has: an iconographic glossary, knowledge about each story, expert readings, and a fixed reading protocol that combines Panofsky's three levels with Alper's four narrative models. No fine-tuning.

Two stages. Stage 1: for every painting, the model tells the story behind it, and we check it against the biblical text and an answer key, across six teaching conditions including a control. Stage 2: for every story with ten or more painters, we compare the readings to find shared and differing motifs, and test them against expert commentary (Sefaria "Art as Midrash") and the painter's period, style and background.

## Repository

- `data/` benchmark paintings per story, metadata, answer keys
- `knowledge/` glossary, story knowledge, annotated examples, prompts and reading protocol
- `src/` collection, validation, prompt conditions, retrieval, experiment runner, evaluation
- `results/` raw outputs, tables, figures
- `docs/` submitted documents and presentations

- `cluster/` SLURM job scripts and setup for the university cluster

The full design, requirements and metrics are in `docs/literature-review/literature-review.pdf` (Hebrew).

## Running it

```
python src/collect/fetch_images.py      # the 356 images are not in git; downloads and checks them
python src/validate/leak.py             # no test painting appears in the knowledge base
python src/run/interpret.py batch --condition C4 --dry-run     # build the prompts without a model
```

On the cluster: `cluster/README.md`. All pipeline steps: `src/README.md`. The corpus: `data/README.md`.

## Status (24.12.2026)

- Literature review and requirements document submitted (10.12).
- Corpus: 15 stories, 356 paintings, split into 95 for learning and 261 for the test.
- Knowledge base, 30 annotated examples and the prompts of all six conditions are written, and frozen at the tag `frozen-v1`.
- Pipeline for reading, judging and scoring is written and checked without a real model.
- Hackathon (24.12): first run of the open model (Qwen3-VL-8B) on the cluster, C0 (no knowledge) against C4 (all of it).
  Results will be added to `results/`.
- Next, until 7.1.2027: the other conditions, the judge model, and a manual check of 120 readings.
