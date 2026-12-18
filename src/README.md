# The pipeline

```
python src/split.py                     # learn / test split per story (the `set` column), checks no overlap
python src/build_answer_keys.py         # data/answer-keys/<story>.csv for the test works
python src/validate/leak.py             # the knowledge says nothing about test works; run before every batch
python src/run/interpret.py batch --condition C4 --dry-run          # build the prompts, call no model
python src/run/interpret.py batch --model vllm --condition C0 --info meta --question closed
python src/run/interpret.py one --image <file> --title "..." --painter "..." --year 1657 --model vllm --condition C4
python src/eval/score.py                # results/summary.md
python src/eval/test_score.py           # self check
```

- **split.py**: 30% of each story to `learn` (examples and knowledge), the rest to `test`. Sefaria and Alper works
  always go to test. Works without an image get `none`. Stable: the order comes from a hash of the work id.
- **build_answer_keys.py**: story, moment and verses of every test work from the corpus. `expert_reading` is filled
  by hand from the Sefaria sheet in `expert_source` (17 works); a rerun keeps what was written.
- **conditions/build.py**: the prompt of each condition, always in the same order: knowledge, examples, painting,
  metadata, question. C0 nothing, C1 glossary, C2 retrieved story passages, C3 three annotated examples from other
  stories (`--examples same` for the same story), C4 all of them plus the reading protocol, CTRL irrelevant text of
  the same length as the C4 knowledge text (without the example images). Retrieval is keyword based and uses a
  first-pass description of the painting by the same model (cached in `results/descriptions/`).
- **run/interpret.py**: one reading = image + metadata in, JSON out (three levels, visual evidence for each claim).
  Each run is saved in `results/runs/<model>/<condition>-<info>-<question>/<work id>.json` with the full prompt.
  A batch skips works that already have a file, so a stopped batch just runs again. A failed leak check stops it.
- **Models**: all through an OpenAI compatible endpoint. `vllm` = the open model on the cluster (set `VLLM_URL`),
  `local` = Ollama, `claude`, `gemini`, `openai`, `grok` = closed models. Keys go in `.env`, never in git.
- **eval/score.py**: closed question story accuracy, how often the model says it knows the work, how often it names
  the right painter, mean seconds. By model, condition, info, question and fame.
