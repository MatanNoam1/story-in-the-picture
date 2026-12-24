#!/bin/bash
# Run once on a login node (it has internet; compute nodes may not). Safe to run again: it continues where it stopped.
#   bash cluster/setup.sh          # environment, images and the tested model
#   JUDGE=1 bash cluster/setup.sh  # also the judge model (30GB)
#   OLD_CUDA=1 bash cluster/setup.sh   # when nvidia-smi on a GPU node shows a CUDA version below 13
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs
module load anaconda 2>/dev/null || true
source "$(conda info --base)/etc/profile.d/conda.sh"
conda env list | grep -q '^sitp ' || conda create -y -n sitp python=3.11
source cluster/env.sh
pip install pillow
python src/collect/fetch_images.py > logs/images.log 2>&1 &   # about 25 minutes, Commons is slow on purpose
IMAGES=$!
if [ -n "${OLD_CUDA:-}" ]; then   # 0.32.0 is the last vLLM release with CUDA 12.9 binaries
  pip install uv
  uv pip install "vllm==0.32.0" --extra-index-url https://wheels.vllm.ai/0.32.0/cu129 --torch-backend=cu129
else
  pip install "vllm>=0.11"
fi
pip install pillow huggingface_hub
python -c "import vllm, PIL; print('vllm', vllm.__version__)"
hf download "${MODEL_ID:-Qwen/Qwen3-VL-8B-Instruct}"
if [ -n "${JUDGE:-}" ]; then hf download "${JUDGE_ID:-OpenGVLab/InternVL3-14B}"; fi
echo "model ready, waiting for the images (progress: tail logs/images.log)"
wait $IMAGES || { echo "IMAGES: some are missing or differ, see the end of logs/images.log"; tail -5 logs/images.log; }
echo "setup done"
