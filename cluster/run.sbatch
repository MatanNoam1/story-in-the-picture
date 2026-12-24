#!/bin/bash
# One SLURM job: start vLLM with the tested model on one GPU, run the readings, stop the server.
#   sbatch cluster/run.sbatch                       # every condition, meta and nometa, open and closed
#   CONDITIONS="C0 C4" STORY=sarah-hagar sbatch cluster/run.sbatch
# Resumable: a reading already in results/runs/ is skipped, so a job that hits its time limit is just resubmitted.
# shortcut: partition and GPU names are placeholders until the cluster account is open; check the cluster guide.
#SBATCH --job-name=sitp-run
#SBATCH --partition=main
#SBATCH --gpus=1
#SBATCH --mem=48G
#SBATCH --cpus-per-task=8
#SBATCH --time=0-05:00:00
#SBATCH --output=logs/run-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs
source cluster/env.sh

MODEL_ID="${MODEL_ID:-Qwen/Qwen3-VL-8B-Instruct}"   # M1: one locked version for every condition
# order = priority: if the day runs out, C0 and C4 (no knowledge / all of it) and the closed question are done first
CONDITIONS="${CONDITIONS:-C0 C4 C1 C2 C3 CTRL}"
INFOS="${INFOS:-meta nometa}"
QUESTIONS="${QUESTIONS:-closed open}"
export WORKERS="${WORKERS:-16}"   # parallel requests; vLLM batches them on the GPU
PORT="${PORT:-8000}"

# M2: 16K context and several images per query (C3 and C4 send up to 4)
vllm serve "$MODEL_ID" --port "$PORT" --max-model-len 16384 --limit-mm-per-prompt '{"image": 4}' \
  --seed 0 --gpu-memory-utilization 0.90 > "logs/vllm-$SLURM_JOB_ID.log" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT
for i in $(seq 1 120); do curl -sf "http://localhost:$PORT/v1/models" > /dev/null && break; sleep 10; done
curl -sf "http://localhost:$PORT/v1/models" > /dev/null || { echo "vLLM did not start"; tail -50 "logs/vllm-$SLURM_JOB_ID.log"; exit 1; }

export VLLM_URL="http://localhost:$PORT/v1"
python src/collect/fetch_images.py --check || echo "WARNING: images missing or different, see the list above"
python src/validate/leak.py
# the prompts, knowledge and prompt builder must match the frozen tag (K6, E2); a change needs a new tag
if git rev-parse -q --verify frozen-v1 > /dev/null; then
  git diff --quiet frozen-v1 -- knowledge src/conditions src/run || { echo "prompts changed since frozen-v1"; git diff --stat frozen-v1 -- knowledge src/conditions src/run; exit 1; }
else echo "warning: no frozen-v1 tag here, prompts not checked"; fi
for c in $CONDITIONS; do for i in $INFOS; do for q in $QUESTIONS; do
  python src/run/interpret.py batch --model vllm --model-id "$MODEL_ID" --condition "$c" --info "$i" --question "$q" ${STORY:+--story "$STORY"} ${LIMIT:+--limit "$LIMIT"}
done; done; done
python src/eval/score.py > /dev/null
echo "done: results/summary.md"
