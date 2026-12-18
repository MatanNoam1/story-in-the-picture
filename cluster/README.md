# Running on the university GPU cluster (SLURM)

Nothing here has run yet: it waits for the cluster account. The partition, GPU and module names in the
scripts are placeholders (marked `shortcut:`); fix them from the cluster guide before the first job.

1. Copy the repo with its images (`data/raw/` is not in git, about 460MB) to the project storage, for example
   `rsync -a story-in-the-picture/ user@cluster:/path/to/project/`.
2. `bash cluster/setup.sh` once on a login node.
3. Pilot: `CONDITIONS="C0 C4" INFOS=meta QUESTIONS=closed LIMIT=5 sbatch cluster/run.sbatch`, then read
   `logs/run-<job>.out` and a few files in `results/runs/`.
4. Main run: `sbatch cluster/run.sbatch` (all 6 conditions x meta/nometa x open/closed x 261 test works,
   6264 readings). Resubmit the same command if a job ends on its time limit: finished readings are skipped.
5. Judge: `sbatch cluster/judge.sbatch` after the readings.
6. `python src/eval/score.py` writes `results/summary.md`; `python src/eval/labels.py sample` draws the manual check (E3).

Before step 4, freeze the prompts and the knowledge (K6, E2): commit and tag, for example `git tag frozen-v1`.
