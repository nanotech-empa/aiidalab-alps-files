"""Qualify the Fulqrum CPU executable from an explicit installation prefix."""

import argparse
import hashlib
import json
import socket
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def synthetic_inputs(work):
    # In the one-alpha-electron sector, H is the one-body matrix plus the core.
    matrix = np.array([[-1.0, -0.2, 0.1], [-0.2, -0.3, 0.15], [0.1, 0.15, 0.5]])
    core = 0.25
    integrals = work / "FCIDUMP"
    header = "&FCI NORB=3, NELEC=1, MS2=1, ORBSYM=1,1,1, ISYM=1, &END\n"
    terms = [
        f"{matrix[i, j]} {i+1} {j+1} 0 0\n" for i in range(3) for j in range(i + 1)
    ]
    integrals.write_text(header + "".join(terms) + f"{core} 0 0 0 0\n")
    determinants = work / "determinants.npy"
    np.save(determinants, np.array([4, 1, 2], dtype=np.uint64))
    energies, vectors = np.linalg.eigh(matrix + core * np.eye(3))
    return integrals, determinants, (np.array([1, 2, 4]), energies[:2], vectors[:, :2])


def controlled_inputs(reference, integrals):
    keys = reference / "a2-512.npy"
    archive = reference / "a2-512-reference-vectors.npz"
    for path, expected in [
        (integrals, "03bbc1550af52684ff6a514c7b58e3ae4c3be412b33103847931c67c7b937ee9"),
        (keys, "02276e07fe2775cc06dcd2615ab5cdc3ad652ea878d622dcfe70826f1d0cef37"),
        (archive, "ca2eb12f6f3e9ebe8ad0f02ce355672f927e27aa1b2403097344e2c9a96dbcdc"),
    ]:
        require(digest(path) == expected, f"Unexpected reference file: {path.name}")
    with np.load(archive, allow_pickle=False) as ref:
        return integrals, keys, (ref["keys"], ref["energies"], ref["vectors"])


def verify(output, integrals, determinants, reference):
    keys, energies, vectors = reference
    result = json.loads((output / "result.json").read_text())
    require(
        result["backend"] == "cpu"
        and result["fulqrum"] == "1.0.0rc1"
        and result["ranks"] == 1
        and result["devices"] == [],
        "Wrong provider",
    )
    require(
        result["hamiltonian_sha256"] == digest(integrals)
        and result["determinants_sha256"] == digest(determinants),
        "Input mismatch",
    )
    require(result["dimension"] == len(keys), "Unexpected subspace dimension")
    with np.load(output / "states.npz", allow_pickle=False) as states:
        found = states["determinant_uint64"]
        order = np.argsort(found)
        require(
            found.dtype == np.uint64 and np.array_equal(found[order], keys),
            "Wrong determinant basis",
        )
        coefficients = states["ci_vectors"][order]
        require(
            coefficients.shape == vectors.shape == (len(keys), 2),
            "Wrong CI vector shape",
        )
        np.testing.assert_allclose(
            coefficients.T @ coefficients, np.eye(2), rtol=0, atol=1e-8
        )
        overlaps = np.abs(np.einsum("ij,ij->j", coefficients, vectors))
        np.testing.assert_allclose(overlaps, np.ones(2), rtol=0, atol=1e-8)
        np.testing.assert_array_equal(
            states["energies_hartree"], result["energies_hartree"]
        )
    measured = np.asarray(result["energies_hartree"])
    residuals = np.asarray(result["residual_hartree"])
    require(measured.shape == residuals.shape == (2,), "Expected two roots")
    np.testing.assert_allclose(measured, energies, rtol=0, atol=1e-7)
    require(np.all((0 <= residuals) & (residuals <= 1e-7)), "Excessive residual")
    return {
        "dimension": len(keys),
        "energies_hartree": measured.tolist(),
        "absolute_error_hartree": np.abs(measured - energies).tolist(),
        "residual_hartree": residuals.tolist(),
        "absolute_vector_overlaps": overlaps.tolist(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("--reference-dir", type=Path)
    parser.add_argument("--fcidump", type=Path)
    args = parser.parse_args()
    if bool(args.reference_dir) != bool(args.fcidump):
        parser.error("--reference-dir and --fcidump must be provided together")
    prefix = args.prefix.resolve(strict=True)
    exe = (prefix / "bin/fulqrum").resolve(strict=True)
    require(exe.is_relative_to(prefix), "Executable outside requested prefix")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        if args.reference_dir:
            inputs = controlled_inputs(
                args.reference_dir.resolve(), args.fcidump.resolve()
            )
        else:
            inputs = synthetic_inputs(work)
        integrals, determinants, reference = inputs
        subprocess.run(
            [
                str(exe),
                "--fcidump",
                str(integrals),
                "--determinants",
                str(determinants),
                "--roots",
                "2",
                "--tol",
                "1e-9",
            ],
            cwd=work,
            stdout=sys.stderr,
            check=True,
        )
        receipt = verify(work, integrals, determinants, reference)
    print(json.dumps(dict(host=socket.gethostname(), executable=str(exe), **receipt)))


if __name__ == "__main__":
    main()
