// Apply one completed Cantera chemistry substep.
// The external worker must write these OpenFOAM fields into the current time
// directory before this include is reached:
//   canteraT [K], canteraP [Pa], canteraRho [kg/m3],
//   canteraInternalEnergy [J/kg], canteraY_<species> [dimensionless].
//
// This is a file-backed test seam. HELICS transport is a later integration.

volScalarField canteraT
(
    IOobject
    (
        "canteraT",
        runTime.timeName(),
        mesh,
        IOobject::MUST_READ,
        IOobject::NO_WRITE
    ),
    mesh
);

volScalarField canteraP
(
    IOobject
    (
        "canteraP",
        runTime.timeName(),
        mesh,
        IOobject::MUST_READ,
        IOobject::NO_WRITE
    ),
    mesh
);

volScalarField canteraRho
(
    IOobject
    (
        "canteraRho",
        runTime.timeName(),
        mesh,
        IOobject::MUST_READ,
        IOobject::NO_WRITE
    ),
    mesh
);

volScalarField canteraInternalEnergy
(
    IOobject
    (
        "canteraInternalEnergy",
        runTime.timeName(),
        mesh,
        IOobject::MUST_READ,
        IOobject::NO_WRITE
    ),
    mesh
);

// Set the independent state variables. Do not assign Cantera absolute
// enthalpy to thermo.he(): this solver uses psiReactionThermo with
// sensibleEnthalpy. First rebuild the sensible enthalpy field from the
// Cantera T/p/Y state. hePsiThermo::correct() then updates T-dependent
// properties from a thermodynamically consistent he field.
thermo.T() = canteraT;
p = canteraP;

forAll(Y, i)
{
    volScalarField canteraYi
    (
        IOobject
        (
            "canteraY_" + Y[i].name(),
            runTime.timeName(),
            mesh,
            IOobject::MUST_READ,
            IOobject::NO_WRITE
        ),
        mesh
    );

    Y[i] = canteraYi;
}

// hePsiThermo treats he as its solved energy variable. Rebuild the sensible
// enthalpy from the imported T/p/Y before calling correct(), otherwise the
// old OpenFOAM he field can move T away from the Cantera state.
thermo.he() = thermo.he(p, thermo.T());
thermo.correct();
rho = thermo.rho();

// Verify equation-of-state density and absolute internal energy in every cell.
// For an ideal-gas mixture: u_abs = sum_k(Y_k h_abs,k) - p/rho.
scalar maxRhoRelError = 0;
scalar maxURelError = 0;

forAll(rho, celli)
{
    scalar sumY = 0;
    scalar hAbs = 0;

    forAll(Y, i)
    {
        sumY += Y[i][celli];
        hAbs +=
            Y[i][celli]
           *composition.Ha(i, p[celli], thermo.T()[celli]);
    }

    if (mag(sumY - 1.0) > 1e-10)
    {
        FatalErrorInFunction
            << "Cantera mass fractions do not sum to one in cell " << celli
            << ": " << sumY << exit(FatalError);
    }

    const scalar rhoScale = max(mag(canteraRho[celli]), scalar(1e-30));
    const scalar rhoError =
        mag(rho[celli] - canteraRho[celli])/rhoScale;

    const scalar uFoam = hAbs - p[celli]/rho[celli];
    const scalar uScale = max(mag(canteraInternalEnergy[celli]), scalar(1));
    const scalar uError =
        mag(uFoam - canteraInternalEnergy[celli])/uScale;

    maxRhoRelError = max(maxRhoRelError, rhoError);
    maxURelError = max(maxURelError, uError);
}

reduce(maxRhoRelError, maxOp<scalar>());
reduce(maxURelError, maxOp<scalar>());

if (mesh.nCells())
{
    Info().precision(16);
    scalar sampleHAbs = 0;
    scalar sampleYSum = 0;
    scalar sampleInvW = 0;
    forAll(Y, i)
    {
        sampleYSum += Y[i][0];
        sampleInvW += Y[i][0]/composition.W(i);
        sampleHAbs +=
            Y[i][0]*composition.Ha(i, p[0], thermo.T()[0]);
    }

    const scalar sampleWmix = 1/sampleInvW;
    const scalar Ru = 8314.46261815324;
    const scalar sampleWCantera =
        canteraRho[0]*Ru*canteraT[0]/canteraP[0];
    tmp<volScalarField> tThermoW(thermo.W());
    const volScalarField& thermoW = tThermoW();
    const scalar sampleRhoIdeal =
        p[0]*sampleWmix/(Ru*thermo.T()[0]);
    const scalar samplePsiFoam = thermo.psi()[0];
    const scalar samplePsiIdeal = sampleWmix/(Ru*thermo.T()[0]);
    const scalar sampleUFoam = sampleHAbs - p[0]/rho[0];

    Info<< "Cantera/OpenFOAM diagnostic: T_FOAM=" << thermo.T()[0]
        << " T_Cantera=" << canteraT[0]
        << " p_FOAM=" << p[0]
        << " p_Cantera=" << canteraP[0]
        << " rho_FOAM=" << rho[0]
        << " rho_Cantera=" << canteraRho[0]
        << " u_FOAM=" << sampleUFoam
        << " u_Cantera=" << canteraInternalEnergy[0]
        << " sumY=" << sampleYSum
        << " Wmix_FOAM=" << sampleWmix
        << " Wmix_Cantera=" << sampleWCantera
        << " Wmix_thermo=" << thermoW[0]
        << " rho_ideal_from_FOAM_Y=" << sampleRhoIdeal
        << " psi_FOAM=" << samplePsiFoam
        << " psi_ideal=" << samplePsiIdeal
        << " rho_from_psi=" << samplePsiFoam*p[0] << nl;
}

Info<< "Cantera state check: max relative density error = "
    << maxRhoRelError << ", max relative absolute internal-energy error = "
    << maxURelError << nl;

if (maxRhoRelError > 1e-8 || maxURelError > 1e-8)
{
    FatalErrorInFunction
        << "Cantera/OpenFOAM thermodynamic state parity failed"
        << exit(FatalError);
}
