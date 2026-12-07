"""Run the ORCA app's analytic CAS(2,3) ground state against a Block2 prefix."""

import argparse
import json
import os
import shutil
import socket
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def fail(message):
    raise SystemExit(message)


def check(prefix):
    prefix = prefix.resolve(strict=True)
    exe = (prefix / "bin/block2main").resolve(strict=True)
    if not exe.is_relative_to(prefix):
        fail(f"Executable outside requested prefix: {exe}")
    fixture = Path(__file__).resolve().with_name("block2-check")
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for name in ("dmrg.conf", "hamiltonian.fcidump"):
            shutil.copyfile(fixture / name, work / name)
        (work / "scratch").mkdir()
        mps = work / "mps"
        mps.mkdir()
        env = dict(
            os.environ,
            OMP_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
            MKL_NUM_THREADS="1",
        )
        with (work / "dmrg.out").open("w+") as log:
            result = subprocess.run(
                [str(exe), "dmrg.conf"],
                cwd=work,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            log.seek(0)
            output = log.read()
        if (
            result.returncode
            or "Traceback" in output
            or "SPIN ADAPTED - REAL DOMAIN - DOUBLE PREC" not in output
        ):
            fail(output[-3000:])
        e = np.load(mps / "E_oh.npy", allow_pickle=False).reshape(-1)
        sweeps = np.load(mps / "sweep_energies.npy", allow_pickle=False)
        density = np.load(mps / "1pdm.npy", allow_pickle=False)
        if (
            density.shape != (2, 3, 3)
            or sweeps.shape[1:] != (1,)
            or not 25 <= len(sweeps) <= 32
        ):
            fail(f"Unexpected density or sweep shape: {density.shape}, {sweeps.shape}")
        spatial = density.sum(axis=0)
        occupations = np.linalg.eigvalsh(spatial)[::-1]
        np.testing.assert_allclose(e, [-2.0], rtol=0, atol=1e-8)
        np.testing.assert_allclose(sweeps[-2:, 0], [-2.0, -2.0], rtol=0, atol=1e-8)
        np.testing.assert_allclose(spatial, spatial.T, rtol=0, atol=1e-8)
        np.testing.assert_allclose(occupations, [2, 0, 0], rtol=0, atol=1e-7)
        np.testing.assert_allclose(np.trace(spatial), 2, rtol=0, atol=1e-7)
    return {
        "host": socket.gethostname(),
        "executable": str(exe),
        "energy_hartree": e.item(),
        "sweeps": len(sweeps),
        "trace": float(np.trace(spatial)),
        "occupations": occupations.tolist(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    print(json.dumps(check(parser.parse_args().prefix)))
