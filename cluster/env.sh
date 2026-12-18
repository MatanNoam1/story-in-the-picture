# Environment for the cluster jobs. Created once with cluster/setup.sh.
# shortcut: module and conda names are guesses until the cluster guide is read; edit here only.
module load anaconda 2>/dev/null || true
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate sitp
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"   # put this on the project storage if home is small
