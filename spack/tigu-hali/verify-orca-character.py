"""Exercise the Spack launcher with the app's actual worker and a two-AO fixture."""

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

WORKER_SHA = "893467ca78848a30f44ef7b39bb375be41f83b098225e26266467bd2bc3aae64"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(prefix, worker):
    prefix = prefix.resolve(strict=True)
    binary = (prefix / "bin/orca-character").resolve(strict=True)
    require(binary.is_relative_to(prefix), "ORCA helper outside the selected prefix")
    require(
        hashlib.sha256(worker.read_bytes()).hexdigest() == WORKER_SHA,
        "Expected the pinned ORCA app worker",
    )
    # For a symmetric overlap matrix, the bonding/antibonding eigenvectors
    # are (1,+1) and (1,-1), normalized in the AO metric.
    overlap = 0.25
    orbitals = []
    for sign, occupancy, energy in ((1, 2, -0.5), (-1, 0, 0.25)):
        norm = math.sqrt(2 * (1 + sign * overlap))
        orbitals.append(
            {
                "MOCoefficients": [1 / norm, sign / norm],
                "Occupancy": occupancy,
                "OrbitalEnergy": energy,
            }
        )
    atoms = [
        {
            "Idx": i,
            "ElementLabel": "H",
            "NuclearCharge": 1,
            "ElementNumber": 1,
            "Coords": [0, 0, i * 0.78],
        }
        for i in range(2)
    ]
    molecule = {
        "Atoms": atoms,
        "MolecularOrbitals": {
            "MOs": orbitals,
            "OrbitalLabels": ["0H 1s", "1H 1s"],
            "EnergyUnit": "Eh",
        },
        "Charge": 0,
        "Multiplicity": 1,
        "HFTyp": "RHF",
        "S-Matrix": [[1, overlap], [overlap, 1]],
        "CoordinateUnits": "Angstrom",
    }
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        job = Path(tmp)
        shutil.copyfile(worker, job / "orbital_character.py")
        marker = b"orbital-character QA"
        (job / "orbitals.gbw").write_bytes(marker)
        digest = hashlib.sha256(marker).hexdigest()
        request = {
            "file": {"name": "test.gbw", "size_bytes": len(marker), "sha256": digest},
            "source_uuid": "qa",
            "structure_uuid": "qa",
            "kind": "SCF",
            "memory_kb": 65536,
        }
        (job / "request.json").write_text(json.dumps(request))
        (job / "orbitals.json").write_text(json.dumps({"Molecule": molecule}))
        subprocess.run([str(binary), "orbital_character.py"], cwd=job, check=True)
        meta = json.loads((job / "character.json").read_text())
        require(
            meta["source_sha256"] == digest and meta["n_electrons"] == 2,
            "Unexpected orbital source or electron count",
        )
        with np.load(job / "character.npz", allow_pickle=False) as result:
            weights = result["weights"]
            expected = np.zeros((2, 2, 7))
            expected[:, :, 0] = 0.5
            np.testing.assert_allclose(weights, expected, rtol=0, atol=1e-12)
            np.testing.assert_array_equal(result["occupations"], [2, 0])
            return {
                "prefix": str(prefix),
                "max_weight_error": float(np.max(np.abs(weights - expected))),
                "n_orbitals": len(weights),
            }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("worker", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.prefix, args.worker)))
