"""Version 1 exchange-envelope validation and one-cell Cantera chemistry.

This module is a contract test harness, not an OpenFOAM adapter.
"""
from __future__ import annotations

import hashlib
from typing import Any

import cantera as ct


def _finite_number(value: Any) -> bool:
    try:
        import math
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    except TypeError:
        return False


def validate_request(request: dict) -> None:
    required = {
        "contract_version", "run_id", "mesh_id", "step_id", "time_start",
        "delta_t", "cell_ids", "x_centres", "cell_volumes", "density",
        "temperature", "pressure", "mass_fractions", "species_names",
        "mechanism_id",
    }
    missing = required - request.keys()
    if missing:
        raise ValueError(f"request missing fields: {sorted(missing)}")
    if request["contract_version"] != "1.0.0":
        raise ValueError("unsupported contract_version")
    if not request["run_id"] or not request["mesh_id"]:
        raise ValueError("run_id and mesh_id must be non-empty")
    if not isinstance(request["step_id"], int) or request["step_id"] < 0:
        raise ValueError("step_id must be a non-negative integer")
    if not _finite_number(request["time_start"]) or request["time_start"] < 0:
        raise ValueError("time_start must be finite and non-negative")
    if not _finite_number(request["delta_t"]) or request["delta_t"] <= 0:
        raise ValueError("delta_t must be finite and positive")

    ids = request["cell_ids"]
    if not isinstance(ids, list) or not ids or any(not isinstance(i, int) for i in ids):
        raise ValueError("cell_ids must be a non-empty integer list")
    if len(ids) != len(set(ids)):
        raise ValueError("cell_ids must be unique")
    n = len(ids)
    for field in ("x_centres", "cell_volumes", "density", "temperature", "pressure"):
        values = request[field]
        if not isinstance(values, list) or len(values) != n:
            raise ValueError(f"{field} length must match cell_ids")
        if not all(_finite_number(v) for v in values):
            raise ValueError(f"{field} must contain finite numbers")
    for field in ("cell_volumes", "density", "temperature", "pressure"):
        if any(v <= 0 for v in request[field]):
            raise ValueError(f"{field} values must be positive")

    names = request["species_names"]
    fractions = request["mass_fractions"]
    if not isinstance(names, list) or not names or len(names) != len(set(names)):
        raise ValueError("species_names must be a non-empty unique ordered list")
    if not isinstance(fractions, list) or len(fractions) != n:
        raise ValueError("mass_fractions row count must match cell_ids")
    for row in fractions:
        if not isinstance(row, list) or len(row) != len(names):
            raise ValueError("each mass_fractions row must match species_names")
        if not all(_finite_number(v) and v >= 0 for v in row):
            raise ValueError("mass fractions must be finite and non-negative")
        if abs(sum(row) - 1.0) > 1e-10:
            raise ValueError("mass fractions must sum to one within 1e-10")
    mechanism = request["mechanism_id"]
    if not isinstance(mechanism, dict) or not mechanism.get("name") or not mechanism.get("sha256"):
        raise ValueError("mechanism_id requires name and sha256")


def mechanism_sha256() -> str:
    import pathlib
    for directory in ct.get_data_directories():
        path = pathlib.Path(directory) / "gri30.yaml"
        if path.is_file():
            return hashlib.sha256(path.read_bytes()).hexdigest()
    raise FileNotFoundError("Cantera data file gri30.yaml was not found")


def make_one_cell_request(gas: ct.Solution, delta_t: float = 1e-5) -> dict:
    return {
        "contract_version": "1.0.0",
        "run_id": "experiment-001-one-cell-test",
        "mesh_id": "one-cell-mesh-v1",
        "step_id": 0,
        "time_start": 0.0,
        "delta_t": delta_t,
        "cell_ids": [0],
        "x_centres": [0.015],
        "cell_volumes": [1.0e-6],
        "density": [float(gas.density)],
        "temperature": [float(gas.T)],
        "pressure": [float(gas.P)],
        "mass_fractions": [gas.Y.tolist()],
        "species_names": list(gas.species_names),
        "mechanism_id": {
            "name": "Cantera gri30.yaml / GRI-Mech 3.0",
            "sha256": mechanism_sha256(),
        },
    }


def run_one_cell(request: dict) -> dict:
    validate_request(request)
    if len(request["cell_ids"]) != 1:
        raise ValueError("one-cell test accepts exactly one cell")

    gas = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    if request["species_names"] != list(gas.species_names):
        raise ValueError("species order does not match the pinned mechanism")
    if request["mechanism_id"]["sha256"] != mechanism_sha256():
        raise ValueError("mechanism checksum does not match installed gri30.yaml")

    gas.TPY = (
        request["temperature"][0],
        request["pressure"][0],
        request["mass_fractions"][0],
    )
    volume = request["cell_volumes"][0]
    initial_mass = request["density"][0] * volume
    if abs(gas.density - request["density"][0]) / request["density"][0] > 1e-8:
        raise ValueError("request density is inconsistent with T, P, and mass fractions")

    initial_elements = _element_inventory(gas)
    initial_u = float(gas.int_energy_mass)

    reactor = ct.IdealGasReactor(gas, energy="on", clone=True)
    reactor.volume = volume
    network = ct.ReactorNet([reactor])
    network.advance(request["delta_t"])

    phase = reactor.phase
    final_elements = _element_inventory(phase)
    final_u = float(phase.int_energy_mass)
    final_mass = float(reactor.mass)
    if abs(final_mass - initial_mass) / initial_mass > 1e-10:
        raise RuntimeError("constant-volume reactor mass conservation failed")

    element_errors = {}
    for element, before in initial_elements.items():
        after = final_elements[element]
        element_errors[element] = abs(after - before) / max(abs(before), 1e-30)
    max_element_error = max(element_errors.values(), default=0.0)
    energy_error = abs(final_u - initial_u) / max(abs(initial_u), 1.0)
    if max_element_error > 1e-8:
        raise RuntimeError(f"element conservation failed: {element_errors}")
    if energy_error > 1e-8:
        raise RuntimeError(f"internal-energy conservation failed: {energy_error}")

    y = phase.Y.tolist()
    if any(value < 0 for value in y) or abs(sum(y) - 1.0) > 1e-10:
        raise RuntimeError("returned mass fractions failed validation")

    # Reactor phases provide the chemistry state but may not retain a transport
    # model. Evaluate transport on a separate mixture-averaged Solution at the
    # exact final thermodynamic state.
    transport_gas = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    transport_gas.TPY = phase.T, phase.P, phase.Y

    response = {
        "contract_version": request["contract_version"],
        "run_id": request["run_id"],
        "mesh_id": request["mesh_id"],
        "step_id": request["step_id"],
        "time_end": request["time_start"] + request["delta_t"],
        "cell_ids": request["cell_ids"],
        "temperature": [float(phase.T)],
        "pressure": [float(phase.P)],
        "density": [float(phase.density)],
        "absolute_enthalpy": [float(phase.enthalpy_mass)],
        "internal_energy": [float(phase.int_energy_mass)],
        "cp_mass": [float(transport_gas.cp_mass)],
        "mass_fractions": [y],
        "viscosity": [float(transport_gas.viscosity)],
        "thermal_conductivity": [float(transport_gas.thermal_conductivity)],
        "mass_diffusion_coefficients_mass": [transport_gas.mix_diff_coeffs_mass.tolist()],
        "integrator_status": ["success"],
        "mechanism_id": request["mechanism_id"],
        "checks": {
            "mass_relative_error": abs(final_mass - initial_mass) / initial_mass,
            "element_relative_errors": element_errors,
            "maximum_element_relative_error": max_element_error,
            "internal_energy_relative_error": energy_error,
            "mass_fraction_sum_abs_error": abs(sum(y) - 1.0),
        },
    }
    validate_response(request, response)
    return response


def _element_inventory(phase: ct.ThermoPhase) -> dict[str, float]:
    inventory = {}
    for m, element in enumerate(phase.element_names):
        total = 0.0
        for k in range(phase.n_species):
            total += (
                phase.Y[k]
                * phase.n_atoms(k, m)
                / phase.molecular_weights[k]
            )
        inventory[element] = float(total)
    return inventory


def validate_response(request: dict, response: dict) -> None:
    required = {
        "contract_version", "run_id", "mesh_id", "step_id", "time_end",
        "cell_ids", "temperature", "pressure", "density", "absolute_enthalpy", "internal_energy", "cp_mass", "mass_fractions",
        "viscosity", "thermal_conductivity",
        "mass_diffusion_coefficients_mass", "integrator_status", "mechanism_id",
    }
    missing = required - response.keys()
    if missing:
        raise ValueError(f"response missing fields: {sorted(missing)}")
    for key in ("contract_version", "run_id", "mesh_id", "step_id", "cell_ids", "mechanism_id"):
        if response[key] != request[key]:
            raise ValueError(f"response identity mismatch: {key}")
    expected_end = request["time_start"] + request["delta_t"]
    if not _finite_number(response["time_end"]) or abs(response["time_end"] - expected_end) > 1e-12:
        raise ValueError("response time_end does not match request interval")
    for field in (
        "temperature", "pressure", "density", "absolute_enthalpy", "internal_energy", "cp_mass", "mass_fractions", "viscosity",
        "thermal_conductivity", "mass_diffusion_coefficients_mass", "integrator_status",
    ):
        if len(response[field]) != len(request["cell_ids"]):
            raise ValueError(f"response {field} length does not match cell_ids")
    if any(status != "success" for status in response["integrator_status"]):
        raise ValueError("one or more chemistry integrators did not report success")
