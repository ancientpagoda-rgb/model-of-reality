from pathlib import Path
import sys

import cantera as ct
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "experiments" / "001-methane-air-premixed-flame"))
from generate_openfoam_thermo import nasa7_records, render_openfoam


R = ct.gas_constant


def nasa7_cp_h(coeffs, temperature):
    # OpenFOAM JANAF and Cantera NASA7 use the same seven-coefficient form.
    a = coeffs[1:8] if temperature >= coeffs[0] else coeffs[8:15]
    t = temperature
    cp = R * (a[0] + a[1]*t + a[2]*t**2 + a[3]*t**3 + a[4]*t**4)
    h = R * t * (a[0] + a[1]*t/2 + a[2]*t**2/3 + a[3]*t**3/4 + a[4]*t**4/5 + a[5]/t)
    return cp, h


def test_export_contains_all_mechanism_species_and_absolute_enthalpy():
    gas = ct.Solution("gri30.yaml")
    records = nasa7_records(gas)
    rendered = render_openfoam(records)
    assert len(records) == gas.n_species
    assert "absoluteEnthalpy" in rendered
    for name in ("CH4", "O2", "N2", "CO2", "H2O"):
        assert f"\n{name}\n{{" in rendered


def test_nasa7_export_matches_cantera_cp_and_enthalpy():
    gas = ct.Solution("gri30.yaml")
    records = nasa7_records(gas)
    by_name = {record["name"]: record for record in records}
    for name in ("CH4", "O2", "N2", "CO2", "H2O", "OH"):
        species = gas.species(name)
        record = by_name[name]
        coeffs = [record["Tcommon_K"], *record["high_coefficients"], *record["low_coefficients"]]
        for temperature in (500.0, 1200.0, 2200.0):
            cp, h = nasa7_cp_h(coeffs, temperature)
            assert cp == pytest.approx(species.thermo.cp(temperature), rel=1e-12)
            assert h == pytest.approx(species.thermo.h(temperature), rel=1e-12)
