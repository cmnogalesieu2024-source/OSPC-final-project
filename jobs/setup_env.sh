#!/bin/bash
# One-time setup on the cluster (run in the JupyterLab terminal, not sbatch).
# Creates two environments in the repo folder:
#   .venv-gil : standard CPython 3.14 (with the GIL)
#   .venv-ft  : free-threaded CPython 3.14t (no GIL)
set -euo pipefail
cd "$(dirname "$0")/.."

# Install uv into its own small venv: the system Python on the cluster is
# "externally managed" (PEP 668), so a plain `pip install --user` is refused.
if ! command -v uv >/dev/null; then
    if [ ! -x "$HOME/.uv-venv/bin/uv" ]; then
        python3 -m venv "$HOME/.uv-venv"
        "$HOME/.uv-venv/bin/pip" install --quiet uv
    fi
    export PATH="$HOME/.uv-venv/bin:$PATH"
fi

uv python install 3.14 3.14t
# Name the GIL build explicitly: plain "3.14" may pick the free-threaded one
uv venv --python cpython-3.14-linux-x86_64-gnu .venv-gil
uv venv --python 3.14t .venv-ft
for v in .venv-gil .venv-ft; do
    uv pip install --python "$v/bin/python" -r requirements.txt
    "$v/bin/python" -c "import sys, numpy; print('$v', sys.version.split()[0], 'GIL enabled:', sys._is_gil_enabled(), 'numpy', numpy.__version__)"
done
# matplotlib for analysis/plots.py (GIL environment only: plots are made once,
# after the runs, and need no free-threaded build)
uv pip install --python .venv-gil/bin/python matplotlib
