from pathlib import Path
import math
import sys

import cantera as ct
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "experiments" / "001-methane-air-premixed-flame"))
from exchange import make_one_cell_request, run_one_cell, validate_request


def hot_stoichiometric_gas():
    gas = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    gas.set_equivalence_ratio(1.0, "CH4", {"O2": 1.0, "N2": 3.76})
    gas.TP = 1500.0, 100000.0
    return gas


def test_one_cell_exchange_and_conservation():
    gas = hot_stoichiometric_gas()
    request = make_one_cell_request(gas, delta_t=1e-5)
    response = run_one_cell(request)

    assert response["integrator_status"] == ["success"]
    assert math.isfinite(response["absolute_enthalpy"][0])
    assert math.isfinite(response["internal_energy"][0])
    assert response["cp_mass"][0] > 0
    assert response["cell_ids"] == [0]
    assert response["time_end"] == pytest.approx(1e-5)
    assert response["checks"]["mass_relative_error"] <= 1e-10
    assert response["checks"]["maximum_element_relative_error"] <= 1e-8
    assert response["checks"]["internal_energy_relative_error"] <= 1e-8
    assert response["checks"]["mass_fraction_sum_abs_error"] <= 1e-10
    assert len(response["mass_diffusion_coefficients_mass"][0]) == gas.n_species


def test_contract_rejects_bad_species_row_length():
    gas = hot_stoichiometric_gas()
    request = make_one_cell_request(gas)
    request["mass_fractions"][0].pop()
    with pytest.raises(ValueError, match="match species_names"):
        validate_request(request)


def test_contract_rejects_duplicate_cell_ids():
    gas = hot_stoichiometric_gas()
    request = make_one_cell_request(gas)
    request["cell_ids"] = [0, 0]
    with pytest.raises(ValueError, match="unique"):
        validate_request(request)


def test_contract_rejects_stale_or_mismatched_response():
    gas = hot_stoichiometric_gas()
    request = make_one_cell_request(gas)
    response = run_one_cell(request)
    response["step_id"] += 1
    from exchange import validate_response
    with pytest.raises(ValueError, match="identity mismatch"):
        validate_response(request, response)
