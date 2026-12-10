{
    volScalarField& he = thermo.he();

    // Cantera supplies thermal conductivity [W/(m K)] and Cp [J/(kg K)].
    // Their ratio is the dynamic enthalpy-diffusion coefficient [kg/(m s)]
    // expected by the OpenFOAM finite-volume laplacian.
    volScalarField canteraKappa
    (
        IOobject
        (
            "canteraKappa",
            runTime.timeName(),
            mesh,
            IOobject::MUST_READ,
            IOobject::NO_WRITE
        ),
        mesh
    );

    volScalarField canteraCpMass
    (
        IOobject
        (
            "canteraCpMass",
            runTime.timeName(),
            mesh,
            IOobject::MUST_READ,
            IOobject::NO_WRITE
        ),
        mesh
    );

    volScalarField alphaCantera
    (
        IOobject
        (
            "alphaCantera",
            runTime.timeName(),
            mesh,
            IOobject::NO_READ,
            IOobject::NO_WRITE
        ),
        canteraKappa/canteraCpMass
    );

    fvScalarMatrix EEqn
    (
        fvm::ddt(rho, he)
      + mvConvection->fvmDiv(phi, he)
      + fvc::ddt(rho, K)
      + fvc::div(phi, K)
      + (
            he.name() == "e"
          ? fvc::div
            (
                fvc::absolute(phi/fvc::interpolate(rho), U),
                p,
                "div(phiv,p)"
            )
          : -dpdt
        )
      - fvm::laplacian(alphaCantera, he)
     ==
        fvOptions(rho, he)
    );

    // No OpenFOAM heat-release term is permitted. Cantera's adiabatic reactor
    // already accounts for the chemistry energy change in its T/Y update.
    EEqn.relax();
    fvOptions.constrain(EEqn);
    EEqn.solve();
    fvOptions.correct(he);
    thermo.correct();
}
