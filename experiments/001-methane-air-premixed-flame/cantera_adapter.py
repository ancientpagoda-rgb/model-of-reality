"""Cantera-side batch adapter for Experiment 001.

The module accepts and returns the versioned JSON exchange envelope. It does
not import OpenFOAM or HELICS. A transport/federate layer can call this API.
"""
from __future__ import annotations

import cantera as ct

from exchange import (
    _element_inventory,
    mechanism_sha256,
    validate_request,
    validate_response,
)


def run_request(request: dict) -> dict:
    """Advance one independent adiabatic constant-volume reactor per cell."""
    validate_request(request)
    mechanism = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    if request["species_names"] != list(mechanism.species_names):
        raise ValueError("species order does not match the pinned mechanism")
    if request["mechanism_id"]["sha256"] != mechanism_sha256():
        raise ValueError("mechanism checksum does not match installed gri30.yaml")

    reactors = []
    initial_masses = []
    initial_internal_energies = []
    initial_elements = []

    for i in range(len(request["cell_ids"])):
        mechanism.TPY = (
            request["temperature"][i],
            request["pressure"][i],
            request["mass_fractions"][i],
        )
        requested_density = request["density"][i]
        if abs(mechanism.density - requested_density) / requested_density > 1e-8:
            raise ValueError(f"cell {request['cell_ids'][i]} density is inconsistent with T, P, and Y")

        volume = request["cell_volumes"][i]
        reactor = ct.IdealGasReactor(mechanism, energy="on", clone=True)
        reactor.volume = volume
        reactors.append(reactor)
        initial_masses.append(requested_density * volume)
        initial_internal_energies.append(float(mechanism.int_energy_mass))
        initial_elements.append(_element_inventory(mechanism))

    network = ct.ReactorNet(reactors)
    # Each reactor starts at its own t=0. The requested interval is delta_t,
    # while time_start is the global simulation clock in the envelope.
    network.advance(request["delta_t"])

    transport_gas = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    response = {
        "contract_version": request["contract_version"],
        "run_id": request["run_id"],
        "mesh_id": request["mesh_id"],
        "step_id": request["step_id"],
        "time_end": request["time_start"] + request["delta_t"],
        "cell_ids": list(request["cell_ids"]),
        "temperature": [],
        "pressure": [],
        "density": [],
        "absolute_enthalpy": [],
        "internal_energy": [],
        "cp_mass": [],
        "mass_fractions": [],
        "viscosity": [],
        "thermal_conductivity": [],
        "mass_diffusion_coefficients_mass": [],
        "integrator_status": [],
        "mechanism_id": request["mechanism_id"],
        "checks": {
            "mass_relative_error": [],
            "element_relative_errors": [],
            "internal_energy_relative_error": [],
            "mass_fraction_sum_abs_error": [],
        },
    }

    for i, reactor in enumerate(reactors):
        phase = reactor.phase
        final_mass = float(reactor.mass)
        mass_error = abs(final_mass - initial_masses[i]) / initial_masses[i]
        element_after = _element_inventory(phase)
        element_errors = {
            name: abs(element_after[name] - before)
            / max(abs(before), 1e-30)
            for name, before in initial_elements[i].items()
        }
        max_element_error = max(element_errors.values(), default=0.0)
        energy_error = abs(float(phase.int_energy_mass) - initial_internal_energies[i]) / max(
            abs(initial_internal_energies[i]), 1.0
        )
        y = phase.Y.tolist()
        sum_error = abs(sum(y) - 1.0)

        if mass_error > 1e-10:
            raise RuntimeError(f"cell {request['cell_ids'][i]} mass conservation failed")
        if max_element_error > 1e-8:
            raise RuntimeError(f"cell {request['cell_ids'][i]} element conservation failed: {element_errors}")
        if energy_error > 1e-8:
            raise RuntimeError(f"cell {request['cell_ids'][i]} internal-energy conservation failed: {energy_error}")
        if any(value < 0 for value in y) or sum_error > 1e-10:
            raise RuntimeError(f"cell {request['cell_ids'][i]} mass fractions failed validation")

        # Reactor phases may not expose a transport model. Evaluate transport
        # on a separate phase at the exact final T, P, and composition.
        transport_gas.TPY = phase.T, phase.P, phase.Y
        response["temperature"].append(float(phase.T))
        response["pressure"].append(float(phase.P))
        response["density"].append(float(phase.density))
        response["absolute_enthalpy"].append(float(phase.enthalpy_mass))
        response["internal_energy"].append(float(phase.int_energy_mass))
        response["cp_mass"].append(float(transport_gas.cp_mass))
        response["mass_fractions"].append(y)
        response["viscosity"].append(float(transport_gas.viscosity))
        response["thermal_conductivity"].append(float(transport_gas.thermal_conductivity))
        response["mass_diffusion_coefficients_mass"].append(
            transport_gas.mix_diff_coeffs_mass.tolist()
        )
        response["integrator_status"].append("success")
        response["checks"]["mass_relative_error"].append(mass_error)
        response["checks"]["element_relative_errors"].append(element_errors)
        response["checks"]["internal_energy_relative_error"].append(energy_error)
        response["checks"]["mass_fraction_sum_abs_error"].append(sum_error)

    validate_response(request, response)
    return response
