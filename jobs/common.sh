# Sourced by every job script.
cd "$SLURM_SUBMIT_DIR"
# One thread per worker inside NumPy/BLAS, so workers don't oversubscribe cores
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
pick_python() {  # gil | ft
    case "$1" in
        gil) echo .venv-gil/bin/python ;;
        ft)  echo .venv-ft/bin/python ;;
        *)   echo "unknown interpreter '$1' (use gil or ft)" >&2; exit 1 ;;
    esac
}
# nproc obeys OMP_NUM_THREADS, so ask it without that variable
echo "job $SLURM_JOB_ID on $(hostname), $(env -u OMP_NUM_THREADS nproc) CPUs" \
     "(Slurm gave ${SLURM_CPUS_PER_TASK:-?}), load $(cut -d' ' -f1 /proc/loadavg)"
