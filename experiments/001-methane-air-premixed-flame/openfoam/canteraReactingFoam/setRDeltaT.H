// Experiment 001: flow-Courant local time-step control only.
// The stock reactingFoam header also uses Qdot and reaction->R(Yi). Those
// chemistry time scales are not valid when Cantera owns chemistry.

{
    volScalarField& rDeltaT = trDeltaT.ref();
    const dictionary& pimpleDict = pimple.dict();

    const scalar maxCo(pimpleDict.get<scalar>("maxCo"));
    const scalar maxDeltaT
    (
        pimpleDict.getOrDefault<scalar>("maxDeltaT", GREAT)
    );
    const scalar rDeltaTSmoothingCoeff
    (
        pimpleDict.getOrDefault<scalar>("rDeltaTSmoothingCoeff", 0.1)
    );
    const scalar rDeltaTDampingCoeff
    (
        pimpleDict.getOrDefault<scalar>("rDeltaTDampingCoeff", 1.0)
    );

    volScalarField rDeltaT0("rDeltaT0", rDeltaT);

    // Flow Courant time scale only.
    rDeltaT.ref() =
        fvc::surfaceSum(mag(phi))()()
       /((2*maxCo)*mesh.V()*rho());

    rDeltaT.max(1/maxDeltaT);

    Info<< " Flow = "
        << 1/gMax(rDeltaT.primitiveField()) << ", "
        << 1/gMin(rDeltaT.primitiveField()) << endl;

    rDeltaT.correctBoundaryConditions();

    if (rDeltaTSmoothingCoeff < 1)
    {
        fvc::smooth(rDeltaT, rDeltaTSmoothingCoeff);
    }

    if
    (
        rDeltaTDampingCoeff < 1
     && runTime.timeIndex() > runTime.startTimeIndex() + 1
    )
    {
        rDeltaT = max
        (
            rDeltaT,
            (scalar(1) - rDeltaTDampingCoeff)*rDeltaT0
        );
    }

    rDeltaT.correctBoundaryConditions();

    Info<< " Overall = "
        << 1/gMax(rDeltaT.primitiveField())
        << ", " << 1/gMin(rDeltaT.primitiveField()) << endl;
}
