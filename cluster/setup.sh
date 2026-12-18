#!/bin/bash
# Run once on a login node after the account is open: creates the conda env with vLLM and the repo's needs.
set -euo pipefail
module load anaconda 2>/dev/null || true
conda create -y -n sitp python=3.11
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate sitp
pip install "vllm>=0.11" pillow
python -c "import vllm, PIL; print('vllm', vllm.__version__)"
