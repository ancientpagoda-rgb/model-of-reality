#!/usr/bin/env python3
"""Build and run a one-cell OpenCFD v2412/Cantera state-parity case."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import cantera as ct


def run(command: list[str], cwd: Path, log: Path | None = None) -> str:
    result = subprocess.run(
        command, cwd=cwd, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, check=False,
    )
    if log:
        log.write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(
            f"Command failed ({result.returncode}): {' '.join(command)}\n"
            f"{result.stdout[-12000:]}"
        )
    return result.stdout


def replace_entry(text: str, key: str, value: str) -> str:
    pattern = rf"(?m)^(\s*{re.escape(key)}\s+).+?;"
    changed, count = re.subn(pattern, rf"\g<1>{value};", text, count=1)
    if count != 1:
        raise RuntimeError(f"Could not replace dictionary entry {key}")
    return changed


def foam_scalar(name: str, dimensions: str, value: float, patches: list[tuple[str, str]], location: str = "1e-06", fixed_values: dict[str, float] | None = None) -> str:
    boundary = []
    for patch, patch_type in patches:
        if patch_type == "empty":
            boundary.append(f"    {patch}\n    {{\n        type empty;\n    }}")
        elif fixed_values and patch in fixed_values:
            boundary.append(
                f"    {patch}\n    {{\n        type fixedValue;\n        value uniform {fixed_values[patch]:.17g};\n    }}"
            )
        else:
            boundary.append(f"    {patch}\n    {{\n        type zeroGradient;\n    }}")
    return f"""FoamFile
{{
    version 2.0;
    format ascii;
    class volScalarField;
    location "{location}";
    object {name};
}}
dimensions {dimensions};
internalField uniform {value:.17g};
boundaryField
{{
{chr(10).join(boundary)}
}}
"""


def foam_vector(name: str, dimensions: str, value: str, patches: list[tuple[str, str]], location: str = "0") -> str:
    boundary = []
    for patch, patch_type in patches:
        if patch_type == "empty":
            boundary.append(f"    {patch}\n    {{\n        type empty;\n    }}")
        else:
            boundary.append(
                f"    {patch}\n    {{\n        type fixedValue;\n        value uniform {value};\n    }}"
            )
    return f"""FoamFile
{{
    version 2.0;
    format ascii;
    class volVectorField;
    location "{location}";
    object {name};
}}
dimensions {dimensions};
internalField uniform {value};
boundaryField
{{
{chr(10).join(boundary)}
}}
"""


def boundary_patches(path: Path) -> list[tuple[str, str]]:
    text = path.read_text(encoding="utf-8")
    matches = re.findall(
        r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*\n\s*\{\s*\n\s*type\s+([A-Za-z0-9_]+)\s*;",
        text,
    )
    if not matches:
        raise RuntimeError("Could not read patch names from constant/polyMesh/boundary")
    return matches


def make_one_hex(block_mesh: Path) -> None:
    # A purpose-built single hexahedral cell avoids hidden mesh complexity in
    # the reference tutorial. The tutorial supplies only the v2412 chemistry
    # and numerical dictionaries.
    block_mesh.write_text("""FoamFile
{
    version 2.0;
    format ascii;
    class dictionary;
    object blockMeshDict;
}
convertToMeters 1;
vertices
(
    (0 0 0)
    (1 0 0)
    (1 1 0)
    (0 1 0)
    (0 0 1)
    (1 0 1)
    (1 1 1)
    (0 1 1)
);
blocks
(
    hex (0 1 2 3 4 5 6 7) (1 1 1) simpleGrading (1 1 1)
);
edges ();
boundary
(
    inlet
    {
        type patch;
        faces ((0 4 7 3));
    }
    outlet
    {
        type patch;
        faces ((1 2 6 5));
    }
    lowerWall
    {
        type wall;
        faces ((0 1 5 4));
    }
    upperWall
    {
        type wall;
        faces ((3 7 6 2));
    }
    frontAndBack
    {
        type empty;
        faces ((0 3 2 1) (4 5 6 7));
    }
);
mergePatchPairs ();
""", encoding="utf-8")


def write_thermo(gas: ct.Solution, path: Path) -> None:
    lines = [
        "// Cantera 3.2.0 GRI-Mech 3.0 NASA7 coefficients.",
        "// sensibleEnthalpy thermo mapping; absolute energy is checked separately.",
        "",
    ]
    for i, name in enumerate(gas.species_names):
        sp = gas.species(i)
        coeffs = [float(x) for x in sp.thermo.coeffs]
        # Cantera evaluates the NASA7 polynomial at 298 K even when the
        # species metadata starts at 300 K. OpenFOAM clamps below Tlow, so
        # lower the dictionary bound to 298 K without changing coefficients.
        tlow = min(float(sp.thermo.min_temp), 298.0)
        if len(coeffs) != 15:
            raise RuntimeError(f"{name}: expected NASA7 coefficients")
        lines.extend([
            name, "{",
            "    specie", "    {",
            "        nMoles 1;",
            f"        molWeight {float(gas.molecular_weights[i]):.17g};",
            "    }",
            "    elements", "    {",
            *[
                f"        {element} {float(count):.17g};"
                for element, count in sp.composition.items()
                if float(count) != 0.0
            ],
            "    }",
            "    thermodynamics", "    {",
            f"        Tlow {tlow:.17g};",
            f"        Thigh {float(sp.thermo.max_temp):.17g};",
            f"        Tcommon {coeffs[0]:.17g};",
            "        highCpCoeffs (" + " ".join(f"{x:.17g}" for x in coeffs[1:8]) + ");",
            "        lowCpCoeffs (" + " ".join(f"{x:.17g}" for x in coeffs[8:15]) + ");",
            "    }",
            "    transport", "    {",
            # Placeholder Sutherland coefficients from the pinned v2412 GRI tutorial.
            # Cantera viscosity is not yet coupled to the momentum equation.
            "        As 1.67212e-06;",
            "        Ts 170.672;",
            "    }", "}", "",
        ])
    path.write_text("\n".join(lines), encoding="utf-8")


def write_reaction_species(reactions_file: Path, species: list[str]) -> None:
    text = reactions_file.read_text(encoding="utf-8")
    # OpenCFD v2412 foamChemistryReader format stores a count on the line
    # between the keyword and the parenthesized species list.
    pattern = r"(?s)(\bspecies\s+)\d+\s*(\()\s*.*?(\)\s*;)"
    changed, count = re.subn(
        pattern,
        lambda m: (
            m.group(1) + str(len(species)) + "\n" + m.group(2) + "\n    "
            + "\n    ".join(species) + "\n" + m.group(3)
        ),
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError(
            f"Could not locate counted OpenFOAM species list in {reactions_file}"
        )
    reactions_file.write_text(changed, encoding="utf-8")


def set_pimple_controls(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"(?m)^\s*PIMPLE\s*\{", text)
    if not match:
        raise RuntimeError("Reference fvSolution has no PIMPLE dictionary")
    open_brace = text.find("{", match.start())
    depth = 0
    close_brace = -1
    for index in range(open_brace, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                close_brace = index
                break
    if close_brace < 0:
        raise RuntimeError("Unclosed PIMPLE dictionary in fvSolution")
    block = text[open_brace + 1:close_brace]
    settings = {
        "maxCo": "0.5",
        "maxDeltaT": "1e-6",
        "rDeltaTSmoothingCoeff": "1",
        "rDeltaTDampingCoeff": "1",
        "pRefCell": "0",
        "pRefValue": "100000",
    }
    for key, value in settings.items():
        pattern = rf"(?m)^([ \t]*{key}\s+).+?;"
        block, count = re.subn(pattern, rf"\g<1>{value};", block, count=1)
        if count == 0:
            block = "\n" + f"    {key} {value};" + block
    text = text[:open_brace + 1] + block + text[close_brace:]
    path.write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tutorial-root", type=Path, required=True)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    candidates = sorted(args.tutorial_root.glob("*GRI*"))
    tutorial = next(
        (p for p in candidates if (p / "system/blockMeshDict").is_file()
         and (p / "constant/thermophysicalProperties").is_file()
         and (p / "0/CH4").is_file()),
        None,
    )
    if tutorial is None:
        raise RuntimeError(
            f"No GRI reactingFoam tutorial with blockMeshDict, thermophysicalProperties "
            f"and 0/Ydefault under {args.tutorial_root}"
        )

    if args.case.exists():
        shutil.rmtree(args.case)
    args.case.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(tutorial, args.case)
    case = args.case.resolve()
    (case / "constant/polyMesh").mkdir(parents=True, exist_ok=True)

    gas = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    gas.TPX = 298.0, 100000.0, "CH4:1, O2:2, N2:7.52"
    initial_y = gas.Y.copy()
    reactor = ct.IdealGasReactor(gas, energy="on", volume=1.0, clone=True)
    network = ct.ReactorNet([reactor])
    dt = 1e-6
    network.advance(dt)
    phase = reactor.phase
    raw_mass_fractions = phase.Y.copy()
    minimum_raw_mass_fraction = float(raw_mass_fractions.min())
    if minimum_raw_mass_fraction < -1e-12:
        raise RuntimeError(
            "Cantera produced a materially negative species mass fraction: "
            f"min={minimum_raw_mass_fraction}"
        )
    # Cantera's reactor integrator can leave trace species at tiny negative
    # round-off values. Remove only values within the stated numerical floor,
    # then re-normalize before exporting the state to OpenFOAM.
    clipped_mass_fractions = raw_mass_fractions.clip(min=0.0)
    clipped_mass_fractions /= clipped_mass_fractions.sum()
    phase.Y = clipped_mass_fractions
    transport = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    transport.TPY = phase.T, phase.P, phase.Y

    thermo = case / "constant/thermo.compressibleGasGRI"
    write_thermo(gas, thermo)
    thermophysical = case / "constant/thermophysicalProperties"
    thermo_text = thermophysical.read_text(encoding="utf-8")
    thermo_text = re.sub(
        r'foamChemistryThermoFile\s+"[^"]+";',
        'foamChemistryThermoFile "<constant>/thermo.compressibleGasGRI";',
        thermo_text,
    )
    thermophysical.write_text(thermo_text, encoding="utf-8")

    reactions = case / "constant/reactionsGRI"
    if not reactions.is_file():
        reactions = case / "constant/reactions"
    if not reactions.is_file():
        raise RuntimeError("Tutorial does not contain a GRI reactions dictionary")
    write_reaction_species(reactions, list(gas.species_names))
    thermo_text = thermophysical.read_text(encoding="utf-8")
    thermo_text = re.sub(
        r'foamChemistryFile\s+"[^"]+";',
        f'foamChemistryFile "<constant>/{reactions.name}";',
        thermo_text,
    )
    thermophysical.write_text(thermo_text, encoding="utf-8")

    block_mesh = case / "system/blockMeshDict"
    make_one_hex(block_mesh)

    control = case / "system/controlDict"
    control_text = control.read_text(encoding="utf-8")
    control_text = replace_entry(control_text, "application", "canteraReactingFoam")
    control_text = replace_entry(control_text, "startFrom", "startTime")
    control_text = replace_entry(control_text, "startTime", "0")
    control_text = replace_entry(control_text, "stopAt", "endTime")
    control_text = replace_entry(control_text, "endTime", "1e-6")
    control_text = replace_entry(control_text, "deltaT", "1e-6")
    control_text = replace_entry(control_text, "writeControl", "timeStep")
    control_text = replace_entry(control_text, "writeInterval", "1")
    control_text = replace_entry(control_text, "timeFormat", "general")
    control_text = replace_entry(control_text, "timePrecision", "6")
    control.write_text(control_text, encoding="utf-8")
    set_pimple_controls(case / "system/fvSolution")

    run(["blockMesh", "-case", str(case)], case, case / "log.blockMesh")
    mesh_check = run(["checkMesh", "-case", str(case)], case, case / "log.checkMesh")
    if not re.search(r"cells:\s*1\b", mesh_check):
        raise RuntimeError("Generated mesh does not contain exactly one cell")

    patches = boundary_patches(case / "constant/polyMesh/boundary")
    zero = case / "0"
    zero.mkdir(exist_ok=True)
    # Keep tutorial-owned turbulence/transport fields such as alphat.
    # Replace the thermodynamic and species fields below with the Cantera state.
    (zero / "Ydefault").unlink(missing_ok=True)

    (zero / "p").write_text(
        foam_scalar("p", "[1 -1 -2 0 0 0 0]", 100000.0, patches, location="0"),
        encoding="utf-8",
    )
    (zero / "T").write_text(
        foam_scalar("T", "[0 0 0 1 0 0 0]", 298.0, patches, location="0"),
        encoding="utf-8",
    )
    (zero / "U").write_text(
        foam_vector("U", "[0 1 -1 0 0 0 0]", "(0 0 0)", patches, location="0"),
        encoding="utf-8",
    )
    # Give CH4 and inert N2 equal-and-opposite inlet perturbations. This
    # creates a nonzero face diffusion flux while keeping sum(Y)=1 at inlet.
    ch4_i = gas.species_index("CH4")
    n2_i = gas.species_index("N2")
    inlet_delta = min(1e-4, 0.1*float(initial_y[n2_i]))
    for i, (name, y) in enumerate(zip(gas.species_names, initial_y)):
        fixed = {}
        if i == ch4_i:
            fixed["inlet"] = float(y) + inlet_delta
        elif i == n2_i:
            fixed["inlet"] = float(y) - inlet_delta
        (zero / name).write_text(
            foam_scalar(
                name, "[0 0 0 0 0 0 0]", float(y), patches,
                location="0", fixed_values=fixed,
            ),
            encoding="utf-8",
        )

    time_dir = case / "1e-06"
    time_dir.mkdir(exist_ok=True)
    values = {
        "canteraT": ("[0 0 0 1 0 0 0]", float(phase.T)),
        "canteraP": ("[1 -1 -2 0 0 0 0]", float(phase.P)),
        "canteraRho": ("[1 -3 0 0 0 0 0]", float(phase.density)),
        "canteraInternalEnergy": ("[0 2 -2 0 0 0 0]", float(phase.int_energy_mass)),
        "canteraKappa": ("[1 1 -3 -1 0 0 0]", float(transport.thermal_conductivity)),
        "canteraCpMass": ("[0 2 -2 -1 0 0 0]", float(transport.cp_mass)),
    }
    for name, (dims, value) in values.items():
        (time_dir / name).write_text(
            foam_scalar(name, dims, value, patches), encoding="utf-8"
        )
    for i, name in enumerate(gas.species_names):
        (time_dir / f"canteraY_{name}").write_text(
            foam_scalar(f"canteraY_{name}", "[0 0 0 0 0 0 0]", float(phase.Y[i]), patches),
            encoding="utf-8",
        )
        (time_dir / f"canteraD_{name}").write_text(
            foam_scalar(
                f"canteraD_{name}", "[0 2 -1 0 0 0 0]",
                float(transport.mix_diff_coeffs_mass[i]), patches,
            ),
            encoding="utf-8",
        )

    log = case / "log.canteraReactingFoam"
    output = run(
        ["canteraReactingFoam", "-case", str(case)],
        case, log,
    )
    match = re.search(
        r"Cantera state check: max relative density error = ([^, ]+), "
        r"max relative absolute internal-energy error = ([^\s]+)",
        output,
    )
    if not match:
        raise RuntimeError(
            "Solver did not print its thermodynamic parity metrics. "
            f"See {log}\n{output[-10000:]}"
        )
    rho_error, u_error = map(float, match.groups())
    if rho_error > 1e-8 or u_error > 1e-8:
        raise RuntimeError(f"Parity failed: rho={rho_error}, u={u_error}")
    mass_fraction_sum = float(sum(phase.Y))
    if (
        abs(mass_fraction_sum - 1.0) > 1e-10
        or min(float(y) for y in phase.Y) < 0.0
    ):
        raise RuntimeError(
            "Cantera mass fractions failed closure: "
            f"sum={mass_fraction_sum}, min={min(float(y) for y in phase.Y)}"
        )
    flux_match = re.search(
        r"Corrected species diffusion flux check: max relative sum = ([^, ]+), "
        r"max provisional flux = ([^ ]+)",
        output,
    )
    if not flux_match:
        raise RuntimeError("Solver did not report the face-flux closure metrics")
    flux_error, provisional_flux = map(float, flux_match.groups())
    if flux_error > 1e-10 or provisional_flux <= 0:
        raise RuntimeError(
            f"Nontrivial face-flux closure failed: relative sum={flux_error}, "
            f"provisional flux={provisional_flux}"
        )
    if "End" not in output:
        raise RuntimeError("Solver did not complete its time loop")

    report = {
        "test": "Experiment 001 one-cell OpenFOAM v2412 state mapping",
        "tutorial": tutorial.name,
        "mesh_cells": 1,
        "mechanism": "GRI-Mech 3.0",
        "cantera_version": ct.__version__,
        "temperature_K": float(phase.T),
        "pressure_Pa": float(phase.P),
        "density_kg_m3": float(phase.density),
        "absolute_internal_energy_J_kg": float(phase.int_energy_mass),
        "species_count": int(gas.n_species),
        "thermo_temperature_floor_K": 298.0,
        "universal_gas_constant_J_per_mol_K": 8.31446261815324,
        "max_nasa7_lower_bound_extension_K": max(
            max(0.0, float(gas.species(i).thermo.min_temp) - 298.0)
            for i in range(gas.n_species)
        ),
        "mass_fraction_sum": mass_fraction_sum,
        "minimum_raw_mass_fraction_before_roundoff_clip": minimum_raw_mass_fraction,
        "max_relative_density_error": rho_error,
        "max_relative_absolute_internal_energy_error": u_error,
        "max_relative_corrected_diffusion_flux_sum": flux_error,
        "max_provisional_diffusion_flux_kg_s": provisional_flux,
        "solver_completed": True,
        "log_file": str(log),
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
