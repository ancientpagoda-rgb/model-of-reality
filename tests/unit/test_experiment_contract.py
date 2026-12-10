import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "experiments/001-methane-air-premixed-flame/contract.json"


def test_first_reacting_flow_contract_is_valid_json_and_scoped():
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    assert contract["status"] == "cantera_reference_and_python_contract_passed_openfoam_overlay_written_compile_pending"
    assert contract["experiment_id"] == "001-methane-air-premixed-flame"
    assert contract["physical_case"]["equivalence_ratio"] == 1.0
    assert contract["physical_case"]["initial_pressure_Pa"] == 100000.0
    assert contract["physical_case"]["mechanism_file"] == "gri30.yaml"
    assert contract["software"]["openfoam"]["edition"] == "OpenCFD"
    assert contract["software"]["openfoam"]["version"] == "v2412"
    assert contract["software"]["openfoam"]["solver"] == "canteraReactingFoam"
    assert contract["software"]["openfoam"]["stock_solver"] == "reactingFoam"
    assert contract["software"]["openfoam"]["solver_selection_status"] == "selected_source_overlay_written_compile_pending"
    assert contract["implementation"]["adapter_status"] == "cantera_side_batch_adapter_implemented_openfoam_solver_overlay_written_compile_pending"


def test_exchange_contract_covers_required_physical_dimensions():
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    outgoing = {name for name, _unit in contract["fields"]["openfoam_to_cantera"]}
    incoming = {name for name, _unit in contract["fields"]["cantera_to_openfoam"]}
    assert {"cell_ids", "cell_volumes", "density", "temperature", "pressure", "mass_fractions"} <= outgoing
    assert {"cell_ids", "temperature", "pressure", "density", "internal_energy", "mass_fractions", "mass_diffusion_coefficients_mass"} <= incoming
    assert contract["mapping"]["live_mapping"]
    assert contract["time"]["interval_selection"]
    assert contract["checks"]["chemistry"]["element_inventory_relative_max"] > 0
    assert contract["references"]["experiment"]["experimental_laminar_burning_velocity_range_cm_s"] == [35.3, 37.5]
