#!/usr/bin/env bash
set -euo pipefail

if [[ "${WM_PROJECT_VERSION:-}" != "v2412" && "${WM_PROJECT_VERSION:-}" != "2412" ]]; then
    echo "Source the OpenCFD v2412 etc/bashrc before running this script." >&2
    exit 2
fi

python3 "$(dirname "$0")/prepare_solver.py"
solver_dir="${WM_PROJECT_USER_DIR}/applications/solvers/canteraReactingFoam"
(
    cd "$solver_dir"
    wmake
)
