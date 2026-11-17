#!/bin/bash
#SBATCH --job-name=gil-strong
#SBATCH --cpus-per-task=64
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --output=results/logs/%x-%j.out
# Fixed problem size, more workers. 64 CPUs = 32 physical cores x 2 hardware
# threads, so the last step (64 workers) shows the effect of hyper-threading.
#   sbatch jobs/strong_scaling.sbatch gil threads
#   sbatch jobs/strong_scaling.sbatch ft threads
#   sbatch jobs/strong_scaling.sbatch gil processes
#   sbatch jobs/strong_scaling.sbatch gil numpy_vec
#   PATHS=... to override the size (set after calibrating the baseline)
source jobs/common.sh
PY=$(pick_python "$1"); VERSION=$2
PATHS=${PATHS:-36000000}; REPS=${REPS:-5}
for w in ${WORKERS:-1 2 4 8 16 32 64}; do
    $PY run.py --version "$VERSION" --workers "$w" --paths "$PATHS" \
        --reps "$REPS" --out results/strong_scaling.csv
done
