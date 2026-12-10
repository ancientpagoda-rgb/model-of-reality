#!/usr/bin/env bash
# Align OpenCFD v2412's compiled universal gas constant with Cantera 3.2.
#
# v2412 computes thermodynamic::RR once at static initialization from
# physicoChemical::R. A case-level DimensionedConstants override updates R
# but cannot update the already-initialized RR scalar. Patch the pinned
# source and rebuild libOpenFOAM before building/running the coupled solver.
set -euo pipefail

: "${WM_PROJECT_DIR:?Source the OpenCFD v2412 bashrc first}"
case "${WM_PROJECT_VERSION:-}" in
    v2412|2412) ;;
    *) echo "Expected OpenCFD v2412, got ${WM_PROJECT_VERSION:-unset}" >&2; exit 2 ;;
esac

source_file="$WM_PROJECT_DIR/src/OpenFOAM/global/constants/thermodynamic/thermodynamicConstants.C"
library_source="$WM_PROJECT_DIR/src/OpenFOAM"

if [[ ! -f "$source_file" || ! -f "$library_source/Make/files" ]]; then
    echo "OpenFOAM v2412 source tree is required to patch thermodynamic::RR" >&2
    echo "Expected: $source_file" >&2
    exit 2
fi

python3 - "$source_file" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()
old = "const scalar RR = 1e3*physicoChemical::R.value();"
new = "const scalar RR = 8314.46261815324;"

if new in source:
    print("Cantera-compatible thermodynamic::RR patch is already present")
elif old in source:
    path.write_text(source.replace(old, new, 1))
    print(f"Patched {path}: thermodynamic::RR = 8314.46261815324")
else:
    raise SystemExit(
        "Pinned v2412 thermodynamicConstants.C did not match the expected source line"
    )
PY

(
    cd "$library_source"
    wmake libso
)

echo "OpenFOAM thermodynamic::RR patch and libOpenFOAM rebuild passed"
