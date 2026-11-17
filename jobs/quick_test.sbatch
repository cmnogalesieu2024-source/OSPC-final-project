#!/bin/bash
#SBATCH --job-name=gil-quick
#SBATCH --cpus-per-task=8
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --output=results/logs/%x-%j.out
# Small end-to-end check, finishes in well under 5 minutes:
#   sbatch jobs/quick_test.sbatch
source jobs/common.sh
PARAMS=${PARAMS:-data/params.json}
OUT=results/quick_test.csv
for py in gil ft; do
    PY=$(pick_python $py)
    $PY -m pytest -q tests/
    $PY run.py --version sequential --paths 50000 --params $PARAMS --out $OUT
    $PY run.py --version threads --workers 4 --paths 50000 --params $PARAMS --out $OUT
done
PY=$(pick_python gil)
$PY run.py --version processes --workers 4 --paths 50000 --params $PARAMS --out $OUT
$PY run.py --version numpy_vec --workers 4 --paths 50000 --params $PARAMS --out $OUT
