#!/bin/bash
#SBATCH --job-name=gil-characterize
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=01:00:00
#SBATCH --output=results/logs/%x-%j.out
# Shows from measurements that the baseline is CPU-bound.
source jobs/common.sh
PY=$(pick_python gil); PATHS=${PATHS:-1000000}
mkdir -p results/characterization
/usr/bin/time -v $PY run.py --version sequential --paths "$PATHS" \
    --out results/characterization/time_v.csv 2> results/characterization/time_v.txt
strace -c -f -o results/characterization/strace.txt \
    $PY run.py --version sequential --paths 100000 --out results/characterization/strace.csv
$PY -m cProfile -s cumtime run.py --version sequential --paths 200000 \
    --out results/characterization/cprofile.csv > results/characterization/cprofile.txt
echo "after the job: sacct -j $SLURM_JOB_ID --format=JobID,Elapsed,TotalCPU,MaxRSS"
