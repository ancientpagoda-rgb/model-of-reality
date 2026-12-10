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

// Independently verify the corrected diffusion flux sum on every internal
// and boundary face. This check includes the inert species and catches
// inconsistent boundary mass-fraction closure.
surfaceScalarField jCorrectedPhiSum
(
    IOobject
    (
        "jCorrectedPhiSum",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("zero", dimMass/dimTime, Zero)
);

surfaceScalarField jStarPhiAbsSum
(
    IOobject
    (
        "jStarPhiAbsSum",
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
    tmp<surfaceScalarField> tjStarPhi
    (
        -fvc::interpolate(rho*canteraD[i])
       *fvc::snGrad(Y[i])
       *mesh.magSf()
    );

    // Use the complete provisional-flux sum computed above. Do not use
    // jCorrectedPhiSum recursively: each species correction depends on the
    // same total sum of all provisional species fluxes.
    jCorrectedPhiSum +=
        tjStarPhi()
      - fvc::interpolate(Y[i])*jStarPhiSum;
    jStarPhiAbsSum += mag(tjStarPhi());
}

scalar maxCorrectedFlux = 0;
scalar maxProvisionalFlux = 0;

forAll(jCorrectedPhiSum, facei)
{
    maxCorrectedFlux =
        max(maxCorrectedFlux, mag(jCorrectedPhiSum[facei]));
    maxProvisionalFlux =
        max(maxProvisionalFlux, jStarPhiAbsSum[facei]);
}

forAll(jCorrectedPhiSum.boundaryField(), patchi)
{
    forAll(jCorrectedPhiSum.boundaryField()[patchi], facei)
    {
        maxCorrectedFlux = max
        (
            maxCorrectedFlux,
            mag(jCorrectedPhiSum.boundaryField()[patchi][facei])
        );
        maxProvisionalFlux = max
        (
            maxProvisionalFlux,
            jStarPhiAbsSum.boundaryField()[patchi][facei]
        );
    }
}

reduce(maxCorrectedFlux, maxOp<scalar>());
reduce(maxProvisionalFlux, maxOp<scalar>());

const scalar correctedFluxRelativeError =
    maxCorrectedFlux/max(maxProvisionalFlux, scalar(1e-30));

Info<< "Corrected species diffusion flux check: max relative sum = "
    << correctedFluxRelativeError
    << ", max provisional flux = " << maxProvisionalFlux << " kg/s" << nl;

if (correctedFluxRelativeError > 1e-10)
{
    FatalErrorInFunction
        << "Corrected species diffusion fluxes do not sum to zero"
        << exit(FatalError);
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
