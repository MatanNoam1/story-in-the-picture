# Running the experiments (BGU SLURM cluster + two closed models)

Everything here was tested end to end against a fake model server (reading, judge, scoring, parallel calls), but
not yet on the cluster. The partition, GPU and module names are placeholders (marked `shortcut:`); fix them from
the cluster guide before the first job. Register at slurm.bgu.ac.il (BGU WiFi or VPN). Cluster limits: models under
about 30GB, personal storage about 400GB, a project folder on request from the cluster helpdesk.

## Once, when the account is open

1. `git clone` the repo on a login node (or copy it). The images are not in git.
2. `bash cluster/setup.sh`: conda env with vLLM, the 356 images from Commons (about 25 minutes, then a byte check
   against `data/images.sha256`), and the tested model (`JUDGE=1` also downloads the judge
   model, `OLD_CUDA=1` is for a GPU driver below CUDA 13). Only this step needs internet.
   If Commons is blocked from the cluster: copy `data/raw/` from a machine that has it, then
   `python src/collect/fetch_images.py --check`.
3. Fix `#SBATCH --partition` / `--gpus` in `run.sbatch` and `judge.sbatch`, and the module line in `env.sh`.

## The run

4. Pilot, 5 paintings: `CONDITIONS="C0 C4" INFOS=meta QUESTIONS=closed LIMIT=5 sbatch cluster/run.sbatch`.
   Read `logs/run-<job>.out` (seconds per reading, `ok` vs `NO JSON`) and two files in `results/runs/`.
   A new model is only `MODEL_ID=...`.
5. Prompts and knowledge are frozen (K6, E2) at the tag `frozen-v1`. `run.sbatch` and `run_api.sh` stop if
   `knowledge/`, `src/conditions/` or `src/run/` differ from it. A deliberate change after the pilot: commit, then
   `git tag -f frozen-v1` (or `frozen-v2`) and push the tag, so every reading of the main run uses one version.
6. Main run, the night before if the queue is long: `sbatch cluster/run.sbatch` (6 conditions x meta/nometa x
   closed/open x 261 test works = 6264 readings, 16 in parallel). The order is a priority: C0 and C4 and the
   closed question finish first. A job that hits its time limit is resubmitted with the same command.
7. Closed models, from any machine with the images and keys in `.env` (see `.env.example`):
   `bash cluster/run_api.sh gemini` and the same for the second model. Default is the small matrix (C0 and C4,
   meta and nometa, closed: 1044 readings, roughly 5M input and 1M output tokens per model).
8. Judge: `sbatch cluster/judge.sbatch` after the readings (open answers and the three levels).
9. `python src/eval/score.py` writes `results/summary.md`: accuracy, F1, the three levels and hallucinations
   per model, condition, with and without metadata, split by fame (famous / known / obscure), plus the paired test.
   `python src/eval/labels.py sample` draws the 120 readings for the manual check (E3).

## Memory test (known vs unknown)

Every answer has `recognized_work` (does the model know this painting, which title and painter). With `nometa`
the model sees only the image, so `recognized` and `painter` in the summary, split by `fame`, show whether it
recognizes famous works more than obscure ones, and whether its reading is better when it does.
