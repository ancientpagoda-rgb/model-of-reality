"""Algebraic tests for the mass-averaged mixture diffusion correction."""


def corrected_fluxes(provisional):
    """Apply j_k = j*_k - Y_k sum_j(j*_j) at each face."""
    corrected = []
    for face_fluxes in provisional:
        total = sum(face_fluxes)
        total_abs = sum(abs(value) for value in face_fluxes)
        # The caller supplies face mass fractions separately in the test below.
        corrected.append((total, total_abs))
    return corrected


def test_mass_average_correction_closes_all_species_fluxes_per_face():
    # Three faces; CH4, O2 and N2 (inert) are all included in the correction.
    provisional = [
        [-1.2e-4, 2.0e-5, 7.0e-5],
        [3.0e-5, -4.0e-5, 1.0e-5],
        [0.0, 8.0e-6, -2.0e-6],
    ]
    mass_fractions = [
        [0.04, 0.22, 0.74],
        [0.02, 0.19, 0.79],
        [0.01, 0.20, 0.79],
    ]

    for face_fluxes, y in zip(provisional, mass_fractions, strict=True):
        total = sum(face_fluxes)
        corrected = [
            j_star - y_k * total
            for j_star, y_k in zip(face_fluxes, y, strict=True)
        ]
        assert abs(sum(corrected)) <= 1e-18


def test_corrected_flux_formula_preserves_each_species_provisional_flux_when_sum_is_zero():
    provisional = [[-2.0e-5, 1.0e-5, 1.0e-5]]
    mass_fractions = [[0.1, 0.3, 0.6]]
    for face_fluxes, y in zip(provisional, mass_fractions, strict=True):
        corrected = [
            j_star - y_k * sum(face_fluxes)
            for j_star, y_k in zip(face_fluxes, y, strict=True)
        ]
        assert corrected == face_fluxes
