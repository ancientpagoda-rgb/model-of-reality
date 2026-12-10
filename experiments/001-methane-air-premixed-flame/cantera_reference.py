#!/usr/bin/env python3
"""Run the standalone Cantera 3.2.0 methane-air flame reference.

This is a numerical reference only. It does not run OpenFOAM or HELICS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cantera as ct


def mechanism_sha256() -> str:
    for directory in ct.get_data_directories():
        candidate = Path(directory) / "gri30.yaml"
        if candidate.is_file():
            return hashlib.sha256(candidate.read_bytes()).hexdigest()
    raise FileNotFoundError("Cantera data file gri30.yaml was not found")


def run_reference(output_dir: Path, width_m: float = 0.03) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)

    gas = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    gas.set_equivalence_ratio(1.0, "CH4", {"O2": 1.0, "N2": 3.76})
    gas.TP = 298.0, 100_000.0

    flame = ct.FreeFlame(gas, width=width_m)
    flame.transport_model = "mixture-averaged"
    flame.flux_gradient_basis = "mass"
    # Starting refinement criteria. The convergence workflow must tighten
    # these and repeat with a longer domain before claiming a converged result.
    flame.set_refine_criteria(ratio=3.0, slope=0.06, curve=0.12, prune=0.01)
    flame.set_max_grid_points(flame.flame, 10_000)
    flame.solve(loglevel=1, auto=True)

    mechanism_hash = mechanism_sha256()
    solution_path = output_dir / "cantera-freeflame.yaml"
    flame.save(
        str(solution_path),
        name="freeflame",
        description="Experiment 001 stoichiometric methane-air reference",
    )

    result = {
        "experiment_id": "001-methane-air-premixed-flame",
        "status": "reference_solved",
        "cantera_version": ct.__version__,
        "mechanism": "gri30.yaml",
        "mechanism_sha256": mechanism_hash,
        "equivalence_ratio": 1.0,
        "unburned_temperature_K": 298.0,
        "pressure_Pa": 100000.0,
        "transport_model": "mixture-averaged",
        "flux_gradient_basis": "mass",
        "domain_width_m": width_m,
        "grid_points": int(flame.grid.size),
        "flame_speed_m_per_s": float(flame.velocity[0]),
        "flame_speed_cm_per_s": float(flame.velocity[0] * 100.0),
        "maximum_temperature_K": float(flame.T.max()),
        "minimum_temperature_K": float(flame.T.min()),
        "solution_file": solution_path.name,
        "species_names": list(gas.species_names),
        "notes": [
            "Numerical reference only; not independent experimental validation.",
            "Grid and domain convergence are required before scientific acceptance.",
            "GRI-Mech 3.0 is used as an integration-test mechanism, not as a recommended research mechanism.",
        ],
    }
    (output_dir / "reference-summary.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/reference"))
    parser.add_argument("--width-m", type=float, default=0.03)
    args = parser.parse_args()
    result = run_reference(args.output_dir, args.width_m)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
