#!/usr/bin/env python3
"""Export GRI-Mech NASA7 species data in OpenFOAM JANAF dictionary form."""
from __future__ import annotations

import argparse
from pathlib import Path

import cantera as ct


def nasa7_records(gas: ct.Solution) -> list[dict]:
    records = []
    for i, name in enumerate(gas.species_names):
        species = gas.species(i)
        thermo = species.thermo
        coeffs = [float(value) for value in thermo.coeffs]
        if len(coeffs) != 15:
            raise ValueError(f"{name}: expected two-region NASA7 coefficients, got {len(coeffs)}")
        records.append({
            "name": name,
            "molecular_weight_kg_per_kmol": float(gas.molecular_weights[i]),
            "Tlow_K": float(thermo.min_temp),
            "Thigh_K": float(thermo.max_temp),
            "Tcommon_K": coeffs[0],
            "high_coefficients": coeffs[1:8],
            "low_coefficients": coeffs[8:15],
        })
    return records


def _foam_list(values: list[float]) -> str:
    return "(" + " ".join(f"{value:.16g}" for value in values) + ")"


def render_openfoam(records: list[dict]) -> str:
    lines = [
        "// Generated from Cantera 3.2.0 gri30.yaml.",
        "// Do not edit by hand. Regenerate when the mechanism checksum changes.",
        "// Energy convention: absoluteEnthalpy.",
        "",
    ]
    for record in records:
        lines.extend([
            record["name"],
            "{",
            "    specie",
            "    {",
            "        nMoles      1;",
            f"        molWeight   {record['molecular_weight_kg_per_kmol']:.16g};",
            "    }",
            "    thermodynamics",
            "    {",
            f"        Tlow        {record['Tlow_K']:.16g};",
            f"        Thigh       {record['Thigh_K']:.16g};",
            f"        Tcommon     {record['Tcommon_K']:.16g};",
            f"        highCpCoeffs {_foam_list(record['high_coefficients'])};",
            f"        lowCpCoeffs  {_foam_list(record['low_coefficients'])};",
            "    }",
            "}",
            "",
        ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    gas = ct.Solution("gri30.yaml")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_openfoam(nasa7_records(gas)), encoding="utf-8")
    print(f"Wrote {gas.n_species} species to {args.output}")


if __name__ == "__main__":
    main()
