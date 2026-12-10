from pathlib import Path
import sys

import cantera as ct

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "experiments" / "001-methane-air-premixed-flame"))
from cantera_adapter import run_request
from exchange import make_one_cell_request


def hot_gas():
    gas = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    gas.set_equivalence_ratio(1.0, "CH4", {"O2": 1.0, "N2": 3.76})
    gas.TP = 1500.0, 100000.0
    return gas


def test_cantera_adapter_handles_multiple_independent_cells():
    gas = hot_gas()
    request = make_one_cell_request(gas, delta_t=1e-5)
    request["cell_ids"] = [7, 19]
    for field in ("x_centres", "cell_volumes", "density", "temperature", "pressure", "mass_fractions"):
        request[field] = [request[field][0], request[field][0]]
    response = run_request(request)

    assert response["cell_ids"] == [7, 19]
    assert response["integrator_status"] == ["success", "success"]
    assert len(response["temperature"]) == 2
    assert len(response["absolute_enthalpy"]) == 2
    assert len(response["internal_energy"]) == 2
    assert len(response["cp_mass"]) == 2
    assert all(value > 0 for value in response["cp_mass"])
    assert len(response["mass_diffusion_coefficients_mass"]) == 2
    assert max(response["checks"]["mass_relative_error"]) <= 1e-10
    assert max(response["checks"]["internal_energy_relative_error"]) <= 1e-8
