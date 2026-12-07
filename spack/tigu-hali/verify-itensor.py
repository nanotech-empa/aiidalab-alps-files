"""Run the four-site Daint reference in a fresh working directory on one node."""

import argparse
import csv
import hashlib
import json
import math
import socket
import subprocess
from pathlib import Path

FIXTURE = Path(__file__).resolve().with_name("itensor-check")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def spectrum(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    result = {
        (int(row["state"]), int(row["site"]), float(row["omega_meV"])): float(
            row["chi"]
        )
        for row in rows
    }
    require(len(rows) == len(result) == 200, "Expected 200 distinct spectrum points")
    require(
        all(math.isfinite(value) for value in result.values()), "Nonfinite spectrum"
    )
    return result


def compare_spectra(actual, expected):
    require(actual.keys() == expected.keys(), "Spectrum grid differs from Daint")
    delta = max(abs(actual[key] - ref) for key, ref in expected.items())
    require(
        all(
            math.isclose(actual[key], ref, rel_tol=1e-6, abs_tol=1e-8)
            for key, ref in expected.items()
        ),
        f"Spectrum differs from Daint; max absolute difference {delta}",
    )
    return delta


def check(bindir, work):
    bindir = bindir.resolve(strict=True)
    if bindir.name == "bin":
        root = bindir.parent
        receipt = json.loads((root / "empa-model-runtime.json").read_text())
        require(
            receipt["code_extras"]["engine_sha256"]
            == "784c532115ff02208438130c1192a11de9328dfa0b0b3f25a37a92a314f574eb",
            "Unexpected ITensor engine identity",
        )
        for name, digest in receipt["project_files"].items():
            data = (root / "remote/engine/ITensor_env" / name).read_bytes()
            require(hashlib.sha256(data).hexdigest() == digest, "Changed Julia project")
    work.mkdir(mode=0o700)
    for phase, driver in (("ground_state", "gs"), ("segment", "segment")):
        binary = (bindir / f"itensor-spin-{driver}-local").resolve(strict=True)
        require(bindir in binary.parents, "Driver outside selected directory")
        subprocess.run(
            [str(binary), str(FIXTURE / f"{phase}.json")], cwd=work, check=True
        )
        if driver == "gs":
            ground = json.loads((work / "gs_status.json").read_text())
            energy = ground["ground_energy_meV"]
            require(
                ground["state"] == "complete"
                and ground["ground_states"] == 1
                and math.isclose(
                    energy, -(3 + 2 * math.sqrt(3)) / 4, rel_tol=0, abs_tol=1e-7
                ),
                "Ground-state mismatch",
            )
    result = json.loads((work / "segment_status.json").read_text())
    require(
        result["state"] == "complete" and result["completed_tasks"] == 12,
        "Incomplete spectral tasks",
    )
    actual = spectrum(work / "compact_result/spectrum.tsv")
    expected = spectrum(FIXTURE / "reference-daint.tsv")
    delta = compare_spectra(actual, expected)
    return {
        "host": socket.gethostname(),
        "drivers": str(bindir),
        "ground_energy_meV": energy,
        "spectral_tasks": 12,
        "spectrum_points": len(actual),
        "max_abs_chi_difference": delta,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bindir", type=Path)
    parser.add_argument("new_job_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.bindir, args.new_job_directory)))
