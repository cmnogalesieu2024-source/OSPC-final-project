#!/bin/bash
#SBATCH --job-name=gil-weak
#SBATCH --cpus-per-task=64
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --output=results/logs/%x-%j.out
# Problem grows with the workers: PATHS_PER_WORKER paths for each worker.
#   sbatch jobs/weak_scaling.sbatch ft threads
source jobs/common.sh
PY=$(pick_python "$1"); VERSION=$2
PER=${PATHS_PER_WORKER:-2000000}; REPS=${REPS:-5}
for w in ${WORKERS:-1 2 4 8 16 32}; do
    $PY run.py --version "$VERSION" --workers "$w" --paths $((PER * w)) \
        --chunks $((32 * w)) --reps "$REPS" --out results/weak_scaling.csv
done
