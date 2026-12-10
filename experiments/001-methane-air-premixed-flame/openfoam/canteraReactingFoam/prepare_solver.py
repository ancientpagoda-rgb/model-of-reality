#!/usr/bin/env python3
"""Prepare a v2412 reactingFoam source copy with the Experiment 001 overlay.

The build container must provide Python 3 for archive verification and extraction.

This script does not build OpenFOAM itself. Run it inside an initialized
OpenCFD v2412 shell, then run wmake in the generated user application.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
import urllib.request


URL = "https://dl.openfoam.com/source/v2412/OpenFOAM-v2412.tgz"
EXPECTED_MD5 = "9c15c28b30ae86cc47837a8110d8e601"
HERE = Path(__file__).resolve().parent


def download_archive(target: Path) -> None:
    print(f"Downloading {URL}")
    urllib.request.urlretrieve(URL, target)


def safe_extract(archive: Path, destination: Path) -> None:
    with tarfile.open(archive, "r:gz") as tf:
        root = destination.resolve()
        for member in tf.getmembers():
            resolved = (destination / member.name).resolve()
            if root not in resolved.parents and resolved != root:
                raise RuntimeError(f"Unsafe path in source archive: {member.name}")
        tf.extractall(destination)


def find_solver(source_root: Path) -> Path:
    matches = list(source_root.glob("*/applications/solvers/combustion/reactingFoam"))
    matches = [p for p in matches if (p / "reactingFoam.C").is_file()]
    if len(matches) != 1:
        raise RuntimeError(
            "Could not identify one v2412 applications/solvers/combustion/reactingFoam source directory"
        )
    return matches[0]


def main() -> None:
    version = os.environ.get("WM_PROJECT_VERSION", "")
    if version not in ("v2412", "2412"):
        raise SystemExit(
            f"Expected an initialized OpenCFD v2412 environment; WM_PROJECT_VERSION={version!r}"
        )

    user_dir = Path(os.environ["WM_PROJECT_USER_DIR"]).expanduser()
    destination = user_dir / "applications/solvers/canteraReactingFoam"
    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="mor-openfoam-v2412-") as tmp:
        tmpdir = Path(tmp)
        archive = tmpdir / "OpenFOAM-v2412.tgz"
        download_archive(archive)

        md5 = hashlib.md5(archive.read_bytes()).hexdigest()
        if md5 != EXPECTED_MD5:
            raise SystemExit(
                f"OpenFOAM archive MD5 mismatch: expected {EXPECTED_MD5}, received {md5}"
            )
        sha256 = hashlib.sha256(archive.read_bytes()).hexdigest()

        extracted = tmpdir / "source"
        extracted.mkdir()
        safe_extract(archive, extracted)
        stock = find_solver(extracted)

        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(stock, destination)

    # Replace only the two equation includes and add the state-update include.
    for name in ("YEqn.H", "EEqn.H", "CanteraStateUpdate.H"):
        shutil.copy2(HERE / name, destination / name)

    main_cpp = destination / "reactingFoam.C"
    source = main_cpp.read_text(encoding="utf-8")
    marker = "rho = thermo.rho();"
    if source.count(marker) != 1:
        raise SystemExit(
            "Unexpected v2412 reactingFoam.C structure; refusing an ambiguous patch"
        )
    source = source.replace(
        marker,
        '#include "CanteraStateUpdate.H"\n\n' + marker,
        1,
    )
    main_cpp.write_text(source, encoding="utf-8")

    # Remove the stock combustion-model construction and Qdot field. Cantera
    # owns chemistry in this operator-split solver; leaving the OpenFOAM
    # chemistry model active would create a second chemistry path.
    create_fields = destination / "createFields.H"
    fields_source = create_fields.read_text(encoding="utf-8")
    fields_source, reaction_count = re.subn(
        r'Info<<\s*"Creating reaction model\\n"\s*<<\s*endl;\s*'
        r'autoPtr<\s*CombustionModel<\s*psiReactionThermo\s*>\s*>\s*'
        r'reaction\s*\(.*?\n\);',
        "",
        fields_source,
        count=1,
        flags=re.DOTALL,
    )
    fields_source, qdot_count = re.subn(
        r'volScalarField\s+Qdot\s*\(.*?\n\);',
        "",
        fields_source,
        count=1,
        flags=re.DOTALL,
    )
    if reaction_count != 1 or qdot_count != 1:
        raise SystemExit(
            "Unexpected v2412 createFields.H structure; refusing to leave an unverified chemistry source"
        )
    create_fields.write_text(fields_source, encoding="utf-8")

    # The stock local-time-step include also references Qdot and reaction
    # rates. Keep its flow-Courant limit, but remove chemistry-only limits.
    set_r_delta_t = destination / "setRDeltaT.H"
    rdelta_source = set_r_delta_t.read_text(encoding="utf-8")
    rdelta_source, rdelta_count = re.subn(
        r'// Maximum change in cell temperature per iteration.*?'
        r'// Update tho boundary values of the reciprocal time-step',
        "// Update tho boundary values of the reciprocal time-step",
        rdelta_source,
        count=1,
        flags=re.DOTALL,
    )
    if rdelta_count != 1:
        raise SystemExit(
            "Unexpected v2412 setRDeltaT.H structure; refusing to retain stock chemistry time-scale references"
        )
    set_r_delta_t.write_text(rdelta_source, encoding="utf-8")

    make_files = destination / "Make/files"
    lines = make_files.read_text(encoding="utf-8").splitlines()
    exe_lines = [i for i, line in enumerate(lines) if line.lstrip().startswith("EXE")]
    if len(exe_lines) != 1:
        raise SystemExit("Unexpected Make/files: expected exactly one EXE assignment")
    lines[exe_lines[0]] = "EXE = $(FOAM_USER_APPBIN)/canteraReactingFoam"
    make_files.write_text("\n".join(lines) + "\n", encoding="utf-8")

    pin = destination / "source-pin.txt"
    pin.write_text(
        "OpenCFD OpenFOAM v2412\n"
        f"source_url={URL}\n"
        f"md5={md5}\n"
        f"sha256={sha256}\n"
        f"stock_solver={stock.name}\n",
        encoding="utf-8",
    )
    print(f"Prepared {destination}")
    print(f"Source SHA-256: {sha256}")
    print("Next: run wmake in the prepared directory.")


if __name__ == "__main__":
    main()
