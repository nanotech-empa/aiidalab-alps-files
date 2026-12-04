"""Exercise the actual worker executable on a synthetic two-orbital problem."""

import argparse
import hashlib
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

SOURCE_SHA = "d5ab99071241dd1479646a73b1d7a5842d96d807f1193800e01b64ef948a4920"
# One-body diagonal -1, -0.5; hopping 0.1; nuclear offset 0.25.
# With both orbitals occupied by alpha electrons, hopping is Pauli-blocked.
FCIDUMP = """ &FCI NORB=2,NELEC=2,MS2=2,
 ORBSYM=1,1,
 ISYM=1,
 &END
 -1.0  1 1 0 0
 -0.5  2 2 0 0
  0.1  2 1 0 0
  0.25 0 0 0 0
"""


def fail(message):
    raise ValueError(message)


def check(executable, directory):
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    manifest = json.loads(subprocess.check_output([executable, "manifest"], env=env))
    if manifest["source_sha256"] != SOURCE_SHA:
        fail("Unexpected quantum-energy source")
    hamiltonian = directory / "hamiltonian.fcidump"
    hamiltonian.write_bytes(FCIDUMP.encode())
    request = {
        "worker_manifest": manifest,
        "hamiltonian_sha256": hashlib.sha256(hamiltonian.read_bytes()).hexdigest(),
        "native_export": {"charge": 0, "active_space": {"electrons": 2}},
        "sector": {"charge": 0, "ms2": 2},
    }

    def run(operation, settings):
        request["settings"] = settings
        (directory / "request.json").write_text(json.dumps(request))
        subprocess.run([executable, operation], cwd=directory, env=env, check=True)
        result = json.loads((directory / "result.json").read_text())
        if result["operation"] != operation or result["qpu_jobs_submitted"] != 0:
            fail(f"Unexpected operation or hardware activity in {operation}")
        return result

    sectors = {}
    # In the paired sector, near-zero evolution and a fixed seed pick the
    # initial determinant. The full reference can mix both orbitals.
    for ms2, bits, time, expected_projected, expected_full in (
        (2, "0011", 0.125, -1.25, -1.25),
        (0, "0101", 1e-8, -1.75, -1.25 - math.sqrt(0.29)),
    ):
        request["sector"]["ms2"] = ms2
        request.pop("samples_sha256", None)
        request.pop("circuit_manifest", None)
        request["circuit_manifest"] = run(
            "generate",
            {
                "times": [time],
                "groups": 1,
                "randomizations": 1,
                "seed": 47,
                "remove_diagonal": False,
            },
        )
        run("sample-simulator", {"shots": 100, "seed": 47, "max_qubits": 4})
        samples_path = directory / "samples.json"
        samples = json.loads(samples_path.read_text())
        if samples["physical_samples"] or samples["counts"] != {bits: 100}:
            fail(f"Unexpected simulator counts: {samples['counts']}")
        request["samples_sha256"] = hashlib.sha256(
            samples_path.read_bytes()
        ).hexdigest()
        energies = {}
        for solver, expected in (
            ("solve-sampled", expected_projected),
            ("solve-full", expected_full),
        ):
            level = run(solver, {"nroots": 1, "max_dimension": 4, "threads": 1})[
                "levels"
            ][0]
            energies[solver] = level["energy_hartree"]
            if not math.isclose(energies[solver], expected, rel_tol=0, abs_tol=1e-9):
                fail(f"Unexpected {solver} energy: {energies[solver]}")
        sectors[str(ms2)] = {"counts": samples["counts"], "energy_hartree": energies}
    return {
        "worker": str(executable),
        "software": manifest,
        "sectors_ms2": sectors,
        "qpu_jobs_submitted": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path, help="Absolute installed provider prefix")
    prefix = parser.parse_args().prefix
    if not prefix.is_absolute():
        parser.error("An absolute prefix is required")
    worker = (prefix / "bin/quantum-energy").resolve(strict=True)
    if prefix.resolve() not in worker.parents:
        parser.error("The executable resolves outside the supplied prefix")
    with tempfile.TemporaryDirectory(prefix="quantum-check-") as path:
        print(json.dumps(check(worker, Path(path)), indent=2))
