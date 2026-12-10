from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "experiments/001-methane-air-premixed-flame/openfoam/canteraReactingFoam"


def test_species_equation_uses_all_species_mass_average_correction():
    source = (OVERLAY / "YEqn.H").read_text()
    assert '"canteraD_" + Y[i].name()' in source
    assert "forAll(Y, i)" in source
    assert "jStarPhiSum" in source
    assert "fvc::interpolate(Yi)*jStarPhiSum" in source
    assert "fvm::laplacian(rho*canteraD[i], Yi)" in source
    assert "reaction->R(Yi)" not in source


def test_energy_equation_uses_cantera_kappa_over_cp_and_no_qdot():
    source = (OVERLAY / "EEqn.H").read_text()
    assert "canteraKappa/canteraCpMass" in source
    assert "fvm::laplacian(alphaCantera, he)" in source
    assert "Qdot +" not in source
    assert "reaction->Qdot" not in source


def test_state_update_checks_density_and_absolute_internal_energy():
    source = (OVERLAY / "CanteraStateUpdate.H").read_text()
    assert "composition.Ha(i, p[celli], thermo.T()[celli])" in source
    assert "hAbs - p[celli]/rho[celli]" in source
    assert "maxRhoRelError > 1e-8" in source
    assert "maxURelError > 1e-8" in source


def test_builder_pins_and_verifies_the_openfoam_archive():
    source = (OVERLAY / "prepare_solver.py").read_text()
    assert "EXPECTED_MD5 = \"9c15c28b30ae86cc47837a8110d8e601\"" in source
    assert "hashlib.sha256" in source
    assert "EXPECTED_SHA256 = \"c353930105c39b75dac7fa7cfbfc346390caa633a868130fd8c9816ef5f732cd\"" in source
    assert "reactingFoam.C" in source
    assert "Creating reaction model" in source
    assert "volScalarField\\s+Qdot" in source
    assert "reaction_count != 1 or qdot_count != 1" in source
    assert "setRDeltaT.H" in source
    assert 'shutil.copy2(HERE / "setRDeltaT.H"' in source
    time_step = (OVERLAY / "setRDeltaT.H").read_text()
    assert "Qdot" not in time_step
    assert "reaction->" not in time_step
    assert "fvc::surfaceSum(mag(phi))()()" in time_step



def test_openfoam_species_flux_closure_has_runtime_face_check():
    source = (OVERLAY / "YEqn.H").read_text()
    assert "jCorrectedPhiSum" in source
    assert "jStarPhiAbsSum" in source
    assert "jCorrectedPhiSum.boundaryField()" in source
    assert "correctedFluxRelativeError > 1e-10" in source
    assert "Corrected species diffusion fluxes do not sum to zero" in source



def test_state_update_refreshes_sensible_enthalpy_before_thermo_correct():
    source = (OVERLAY / "CanteraStateUpdate.H").read_text()
    refresh = "thermo.he() = thermo.he(p, thermo.T());"
    assert refresh in source
    assert source.index(refresh) < source.index("thermo.correct();")



def test_onecell_case_aligns_gas_constant_and_298k_thermo_floor():
    root = Path(__file__).parents[2]
    source = (
        root
        / "experiments/001-methane-air-premixed-flame/openfoam/canteraReactingFoam/run_onecell_case.py"
    ).read_text()
    patch = (
        root
        / "experiments/001-methane-air-premixed-flame/openfoam/canteraReactingFoam/patch_thermodynamic_constant.sh"
    ).read_text()
    assert "min(float(sp.thermo.min_temp), 298.0)" in source
    assert "const scalar RR = 8314.46261815324;" in patch
    assert "wmake libso" in patch
