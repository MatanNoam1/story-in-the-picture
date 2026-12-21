#!/bin/bash
# The closed models (two of Claude, Gemini, ChatGPT, Grok). Runs on any machine with the images and a key in .env:
#   bash cluster/run_api.sh gemini
#   CONDITIONS="C0 C1 C2 C3 C4 CTRL" QUESTIONS="closed open" bash cluster/run_api.sh claude   # the full matrix
# Default is the small matrix for the hackathon: C0 and C4, with and without metadata, closed question
# (4 x 261 = 1044 readings, roughly 5M input and 1M output tokens). The full matrix is 6264 readings, about 6x that.
# Resumable like run.sbatch: run the same command again after an error or a rate limit.
set -euo pipefail
cd "$(dirname "$0")/.."
MODEL="${1:?usage: bash cluster/run_api.sh claude|gemini|openai|grok}"
CONDITIONS="${CONDITIONS:-C0 C4}"
INFOS="${INFOS:-meta nometa}"
QUESTIONS="${QUESTIONS:-closed}"
export WORKERS="${WORKERS:-4}"   # stay under the provider's rate limit
python src/collect/fetch_images.py --check
python src/validate/leak.py
# the prompts, knowledge and prompt builder must match the frozen tag (K6, E2); a change needs a new tag
if git rev-parse -q --verify frozen-v1 > /dev/null; then
  git diff --quiet frozen-v1 -- knowledge src/conditions src/run || { echo "prompts changed since frozen-v1"; git diff --stat frozen-v1 -- knowledge src/conditions src/run; exit 1; }
else echo "warning: no frozen-v1 tag here, prompts not checked"; fi
for c in $CONDITIONS; do for i in $INFOS; do for q in $QUESTIONS; do
  python src/run/interpret.py batch --model "$MODEL" ${MODEL_ID:+--model-id "$MODEL_ID"} --condition "$c" --info "$i" --question "$q" ${STORY:+--story "$STORY"} ${LIMIT:+--limit "$LIMIT"}
done; done; done
python src/eval/score.py > /dev/null
echo "done: results/summary.md"
