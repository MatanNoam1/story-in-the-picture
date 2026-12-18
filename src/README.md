# The pipeline

```
python src/split.py                     # learn / test split per story (the `set` column), checks no overlap
python src/run/interpret.py one --image <file> --title "..." --painter "..." --year 1657 --model local
python src/run/interpret.py batch --model local --cond meta --question closed --set test
python src/eval/score.py                # results/summary.md
python src/eval/test_score.py           # self check
```

- **split.py**: 30% of each story to `learn` (examples and knowledge), the rest to `test`. Sefaria and Alper works
  always go to test. Works without an image get `none`. Stable: the order comes from a hash of the work id.
- **run/interpret.py**: one reading = image + metadata (title, painter, year) in, JSON out with Panofsky's three
  levels, level 3 read as visual midrash, and the visual evidence for every claim. Each run is saved in
  `results/runs/<model>/<cond>-<question>/<work id>.json` with the full prompt, the model id, the answer and the
  time. A batch skips works that already have a file, so a stopped batch just runs again.
- **Models**: all through an OpenAI compatible endpoint. `local` = Ollama on this machine, `vllm` = the open model
  on the cluster (set `VLLM_URL`), `claude`, `gemini`, `openai`, `grok` = closed models. Keys go in `.env`
  (`ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `XAI_API_KEY`), never in git.
- **Conditions**: `meta` gives title, painter and year. `nometa` gives the image only. The gap between them,
  split by fame, is the known vs unknown test.
- **eval/score.py**: closed question story accuracy, how often the model says it knows the work, how often it
  names the right painter, mean seconds. By model, condition, question and fame.
