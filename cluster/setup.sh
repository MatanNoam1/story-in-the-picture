#!/bin/bash
# Run once on a login node after the account is open (login nodes have internet, compute nodes may not):
# creates the conda env, downloads the corpus images and both open models, so a job needs no network.
set -euo pipefail
cd "$(dirname "$0")/.."
module load anaconda 2>/dev/null || true
source "$(conda info --base)/etc/profile.d/conda.sh"
conda env list | grep -q '^sitp ' || conda create -y -n sitp python=3.11
source cluster/env.sh
pip install "vllm>=0.11" pillow huggingface_hub
python -c "import vllm, PIL; print('vllm', vllm.__version__)"
python src/collect/fetch_images.py   # about 25 minutes (Commons allows one image every few seconds), then a byte check
# Cluster limit: stay under about 30GB of weights. Qwen3-VL-8B is about 17GB, InternVL3-14B about 30GB.
huggingface-cli download "${MODEL_ID:-Qwen/Qwen3-VL-8B-Instruct}"
huggingface-cli download "${JUDGE_ID:-OpenGVLab/InternVL3-14B}"
echo "setup done"
