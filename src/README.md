# The pipeline

```
python src/split.py                     # learn / test split per story (the `set` column), checks no overlap
python src/build_answer_keys.py         # data/answer-keys/<story>.csv for the test works
python src/validate/leak.py             # the knowledge says nothing about test works; run before every batch
python src/run/interpret.py batch --condition C4 --dry-run          # build the prompts, call no model
python src/run/interpret.py batch --model vllm --condition C0 --info meta --question closed
python src/run/interpret.py one --image <file> --title "..." --painter "..." --year 1657 --model vllm --condition C4
python src/eval/judge.py --dry-run      # build the judge prompts; --model judge to grade (resumable)
python src/eval/score.py                # results/summary.md
python src/eval/labels.py sample        # draw the manual check of the judge; labels.py agree for kappa
python src/eval/test_score.py           # self check
```

On the cluster the same steps run from `cluster/run.sbatch` and `cluster/judge.sbatch` (see `cluster/README.md`).

- **split.py**: 30% of each story to `learn` (examples and knowledge), the rest to `test`. Sefaria and Alper works
  always go to test. Works without an image get `none`. Stable: the order comes from a hash of the work id.
- **build_answer_keys.py**: story, moment and verses of every test work from the corpus. `expert_reading` holds a
  paraphrase of the Sefaria sheet in `expert_source` (17 works, drafts to check); a rerun keeps what was written.
- **conditions/build.py**: the prompt of each condition, always in the same order: knowledge, examples, painting,
  metadata, question. C0 nothing, C1 glossary, C2 retrieved story passages, C3 three annotated examples from three other
  stories, a fixed set per painting chosen by a hash (`--examples same` for the same story), C4 all of them plus the reading protocol, CTRL irrelevant text of
  the same length as the C4 knowledge text (without the example images). Retrieval is keyword based and uses a
  first-pass description of the painting by the same model (cached in `results/descriptions/`).
- **run/interpret.py**: one reading = image + metadata in, JSON out (three levels, visual evidence for each claim).
  Each run is saved in `results/runs/<model>/<condition>-<info>-<question>/<work id>.json` with the full prompt.
  A batch skips works that already have a file, so a stopped batch just runs again. A failed leak check stops it.
- **Models**: all through an OpenAI compatible endpoint. `vllm` = the open model on the cluster (set `VLLM_URL`),
  `local` = Ollama, `claude`, `gemini`, `openai`, `grok` = closed models. Keys go in `.env`, never in git.
- **eval/judge.py**: a judge model of another family grades each reading blind (it never sees the condition) with
  the rubric in `knowledge/rubric/judge.md`: level 1 against the image, level 2 against the key, the three level 3
  criteria of section 9.2, and the count of visual claims the image does not show (E4).
- **eval/score.py**: closed question story accuracy and macro-F1, how often the model says it knows the work, how
  often it names the right painter, the judge's L1, L2, L3 and hallucination rate, mean seconds. By model,
  condition, info, question and fame. Then the hypothesis test: L3 of C4 against C0 and CTRL, paired McNemar with Holm.
  The mixed-effects regression of section 6.7 is not here yet (needs statsmodels).
- **eval/labels.py**: 20 judged readings per condition for two annotators (E3), and weighted kappa with a 95%
  bootstrap interval between the annotators and the judge.
