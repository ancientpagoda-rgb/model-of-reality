// Experiment 001: mixture-averaged mass diffusion with mass-average correction.
// Scope: 1-D orthogonal mesh. Cantera supplies canteraD_<species> [m2/s].
// The face correction is constructed from the same provisional fluxes used by the diagonal operator.
tmp<fv::convectionScheme<scalar>> mvConvection
(
    fv::convectionScheme<scalar>::New
    (
        mesh,
        fields,
        phi,
        mesh.divScheme("div(phi,Yi_h)")
    )
);

// Read every species diffusivity, including the inert species. The provisional
// face flux sum must include all species before the mass-average correction.
PtrList<volScalarField> canteraD(Y.size());

forAll(Y, i)
{
    canteraD.set
    (
        i,
        new volScalarField
        (
            IOobject
            (
                "canteraD_" + Y[i].name(),
                runTime.timeName(),
                mesh,
                IOobject::MUST_READ,
                IOobject::NO_WRITE
            ),
            mesh
        )
    );
}

surfaceScalarField jStarPhiSum
(
    IOobject
    (
        "jStarPhiSum",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("zero", dimMass/dimTime, Zero)
);

forAll(Y, i)
{
    // Integrated provisional flux j*_k . Sf, in kg/s.
    jStarPhiSum -=
        fvc::interpolate(rho*canteraD[i])
       *fvc::snGrad(Y[i])
       *mesh.magSf();
}

volScalarField Yt(0.0*Y[0]);

forAll(Y, i)
{
    if (i != inertIndex && composition.active(i))
    {
        volScalarField& Yi = Y[i];

        // j_k = j*_k - Y_k sum_j(j*_j).
        // The correction is explicit. The diagonal Fickian part is implicit.
        surfaceScalarField correctionPhi
        (
            IOobject
            (
                "canteraCorrectionPhi_" + Yi.name(),
                runTime.timeName(),
                mesh,
                IOobject::NO_READ,
                IOobject::NO_WRITE
            ),
            fvc::interpolate(Yi)*jStarPhiSum
        );

        fvScalarMatrix YiEqn
        (
            fvm::ddt(rho, Yi)
          + mvConvection->fvmDiv(phi, Yi)
          - fvm::laplacian(rho*canteraD[i], Yi)
         ==
            fvc::div(correctionPhi)
          + fvOptions(rho, Yi)
        );

        YiEqn.relax();
        fvOptions.constrain(YiEqn);
        YiEqn.solve("Yi");
        fvOptions.correct(Yi);
        Yi.clamp_min(0);
        Yt += Yi;
    }
}

// Retain the stock inert-species closure. Since the correction sum above
// includes the inert species, the complete set of face diffusion fluxes
// closes to zero when sum(Y) = 1.
Y[inertIndex] = scalar(1) - Yt;
Y[inertIndex].clamp_min(0);
