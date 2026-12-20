#!/bin/bash
# One SLURM job: start vLLM with the judge model (another family than the tested model, M4) and grade every
# reading in results/runs/ that has no grade yet. Run it after run.sbatch. Resumable like run.sbatch.
#   JUDGE_ID=OpenGVLab/InternVL3-14B sbatch cluster/judge.sbatch
# shortcut: partition and GPU names are placeholders until the cluster account is open.
#SBATCH --job-name=sitp-judge
#SBATCH --partition=main
#SBATCH --gpus=1
#SBATCH --mem=64G
#SBATCH --cpus-per-task=8
#SBATCH --time=0-12:00:00
#SBATCH --output=logs/judge-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs
source cluster/env.sh

JUDGE_ID="${JUDGE_ID:-OpenGVLab/InternVL3-14B}"
PORT="${PORT:-8001}"
export WORKERS="${WORKERS:-16}"
vllm serve "$JUDGE_ID" --port "$PORT" --max-model-len 16384 --limit-mm-per-prompt '{"image": 1}' --seed 0 \
  --trust-remote-code --gpu-memory-utilization 0.90 > "logs/vllm-judge-$SLURM_JOB_ID.log" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT
for i in $(seq 1 120); do curl -sf "http://localhost:$PORT/v1/models" > /dev/null && break; sleep 10; done
curl -sf "http://localhost:$PORT/v1/models" > /dev/null || { echo "vLLM did not start"; exit 1; }

export JUDGE_URL="http://localhost:$PORT/v1"
python src/eval/judge.py --model judge --model-id "$JUDGE_ID" ${LIMIT:+--limit "$LIMIT"}
python src/eval/score.py > /dev/null
echo "done: results/summary.md"
