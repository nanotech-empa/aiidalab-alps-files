"""EMPA CPU launcher for Qiskit Fulqrum and SciPy ARPACK."""

import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
from time import monotonic

import fulqrum as fq
import numpy as np
from fulqrum.convert import fcidump_to_fq_fermionic_op
from scipy.sparse.linalg import eigsh


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def invalid(message):
    raise ValueError(message)


def solve(integrals, determinants, roots, tolerance):
    start = monotonic()
    keys = np.load(determinants, allow_pickle=False)
    if keys.dtype != np.uint64 or keys.ndim != 1 or not 0 < roots < keys.size:
        invalid("Expected uint64 determinant keys and 0 < roots < dimension")
    ordered = np.unique(keys)
    if len(ordered) != len(keys) or not np.isfinite(tolerance) or tolerance <= 0:
        invalid("Invalid tolerance or duplicate determinant")

    operator = fcidump_to_fq_fermionic_op(str(integrals)).extended_jw_transformation()
    width = int(operator.width)
    if width % 2 or not 2 <= width <= 64:
        invalid("Expected 1 to 32 spatial orbitals")
    norb = width // 2
    mask = np.uint64((1 << norb) - 1)
    alpha, beta = keys & mask, keys >> np.uint64(norb)
    sector = [int(alpha[0]).bit_count(), int(beta[0]).bit_count()]
    if (beta > mask).any() or any(
        (np.bitwise_count(strings) != count).any()
        for strings, count in zip((alpha, beta), sector, strict=True)
    ):
        invalid("Keys must belong to one electron sector")

    op, constant = operator.remove_constant_terms()
    op.set_type(2)
    space = fq.Subspace([[format(int(k), f"0{width}b") for k in ordered]])
    matrix = fq.SubspaceHamiltonian(op, space)
    build_seconds = monotonic() - start
    start = monotonic()
    energies, vectors = eigsh(
        matrix,
        k=roots,
        which="SA",
        tol=tolerance / 10,
        v0=np.random.default_rng(20261128).normal(size=len(keys)),
    )
    residuals = np.array(
        [
            np.linalg.norm(matrix @ v - e * v)
            for e, v in zip(energies, vectors.T, strict=True)
        ]
    )
    energies += float(np.real(constant))
    if (
        not np.isfinite(energies).all()
        or not np.isfinite(residuals).all()
        or residuals.max() > max(1e-7, 10 * tolerance)
    ):
        invalid("Unconverged eigenpairs")
    if not np.allclose(vectors.T @ vectors, np.eye(roots), atol=1e-7, rtol=0):
        invalid("Invalid eigenvector normalization")
    np.savez(
        "states.npz",
        determinant_uint64=ordered,
        ci_vectors=vectors,
        energies_hartree=energies,
    )
    result = {
        "backend": "cpu",
        "fulqrum": version("fulqrum"),
        "ranks": 1,
        "devices": [],
        "dimension": len(keys),
        "nelec": sector,
        "spatial_orbitals": norb,
        "build_seconds": build_seconds,
        "solve_and_output_seconds": monotonic() - start,
        "hamiltonian_sha256": digest(integrals),
        "determinants_sha256": digest(determinants),
        "energies_hartree": energies.tolist(),
        "residual_hartree": residuals.tolist(),
    }
    Path("result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fcidump", type=Path, required=True)
    parser.add_argument("--determinants", type=Path, required=True)
    parser.add_argument("--roots", type=int, default=1)
    parser.add_argument("--tol", type=float, default=1e-9)
    args = parser.parse_args()
    solve(args.fcidump, args.determinants, args.roots, args.tol)
