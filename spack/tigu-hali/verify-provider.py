"""Exercise a single Spack root in its loaded module on a compute node."""

import argparse
import itertools
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

FIXTURES = Path(__file__).resolve().with_name("provider-check")


def cube():
    n = 12
    header = (
        "Synthetic Gaussian density\nBohr\n1 0 0 0\n"
        "12 .5 0 0\n12 0 .5 0\n12 0 0 .5\n1 1 3 3 3\n"
    )
    values = [
        math.exp(-sum((i / 2 - 3) ** 2 for i in point))
        for point in itertools.product(range(n), repeat=3)
    ]
    Path("density.cube").write_text(
        header
        + "\n".join(
            " ".join(f"{v:.9e}" for v in values[slice(i, i + 6)])
            for i in range(0, len(values), 6)
        )
        + "\n"
    )


def pocket():
    n = 13
    values = [
        sum(1 + math.cos(2 * math.pi * i / (n - 1)) for i in point) / 10
        for point in itertools.product(range(n), repeat=3)
    ]
    Path("pocket.bxsf").write_text(
        "BEGIN_INFO\n Fermi Energy: 0.07\nEND_INFO\nBEGIN_BLOCK_BANDGRID_3D\n"
        "pocket\nBEGIN_BANDGRID_3D_BANDS\n1\n13 13 13\n"
        "0 0 0\n1 0 0\n0 1 0\n0 0 1\nBAND: 1\n"
        + "\n".join(f"{v:.9e}" for v in values)
        + "\nEND_BANDGRID_3D\nEND_BLOCK_BANDGRID_3D\n"
    )


def verify(name, prefix):
    runtime = prefix / "runtime"
    environment = dict(
        os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONNOUSERSITE="1"
    )
    environment.pop("PYTHONPATH", None)
    checked = []

    def run(program, *args):
        executable = prefix / "bin" / program
        if shutil.which(program) != str(executable):
            msg = f"{program} must resolve to {executable} in the loaded module"
            raise RuntimeError(msg)
        result = subprocess.run(
            [str(executable), *args],
            env=environment,
            text=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=180,
        )
        if result.returncode:
            msg = f"{program} exited {result.returncode}: {result.stdout[-1800:]}"
            raise RuntimeError(msg)
        checked.append(program)
        return result.stdout

    result = {}
    if name == "cp2k-spm":
        data = Path(environment["CP2K_DATA_DIR"])
        assert data.resolve() == (runtime / "share/cp2k/data").resolve()
        assert all(
            (data / f).stat().st_size
            for f in ("BASIS_MOLOPT", "POTENTIAL", "dftd3.dat")
        )
        shutil.copy(FIXTURES / "h2.inp", "h2.inp")
        run("cp2k.psmp", "--version")
        out = run(
            "cp2k-mpirun", "-np", "2", str(prefix / "bin/cp2k.psmp"), "-i", "h2.inp"
        )
        assert "SCF run converged" in out and re.search(
            r"Total number of message passing processes\s+2", out
        )
        energy = float(re.findall(r"ENERGY\|[^\n]*?(-\d+\.\d+)\s*$", out, re.M)[-1])
        assert abs(energy - (-1.165892755244395)) < 1e-7, energy
        result["h2_hartree"] = energy
        for tool in (
            "cp2k-stm-sts-wfn",
            "cp2k-overlap-from-wfns",
            "cp2k-overlap-to-sparse-npz",
            "cp2k-unfold-wfn-sparse-mpi",
        ):
            assert "usage:" in run(tool, "--help").lower()
    elif name == "wannier90-empa":
        shutil.copy(FIXTURES / "gaas.win", "gaas.win")
        run("wannier90.x", "-pp", "gaas")
        assert "begin nnkpts" in Path("gaas.nnkp").read_text().lower()
        assert "4.0.3" in Path("gaas.wout").read_text()
        assert "5.0.11" in run("wannier90-mpirun", "--version")
    elif name == "wan2skeaf":
        pocket()
        out = run(
            "wan2skeaf",
            "pocket.bxsf",
            "-n",
            "1",
            "-s",
            "fd",
            "-w",
            "0.02",
            "-o",
            "converted",
        )
        assert "Computed Fermi energy" in out and any(Path(".").glob("converted*.bxsf"))
    elif name == "banduppy-worker":
        run(
            "banduppy-python",
            "-I",
            "-c",
            "import banduppy as b, numpy as n; "
            "assert b.Unfolding(supercell=n.eye(3,dtype=int)) is not None",
        )
    elif name == "qe-pp-python":
        run(
            "qe-pp-python",
            "-I",
            "-c",
            "import cloudpickle,numpy as n; from skimage.transform import resize; "
            "from pymatgen.io.common import VolumetricData; "
            "reduce=cloudpickle.loads(cloudpickle.dumps("
            "lambda x:resize(x,(3,3,3),preserve_range=True))); "
            "a=reduce(n.full((6,6,6),7.)); "
            "assert a.shape==(3,3,3) and n.allclose(a,7.)",
        )
    elif name == "bader-empa":
        cube()
        run("bader", "density.cube")
        out = Path("ACF.dat").read_text()
        charge = float(re.search(r"NUMBER OF ELECTRONS:\s*([\d.]+)", out)[1])
        assert abs(charge - math.pi**1.5) < 0.02, charge
        result["integrated_electrons"] = charge
    elif name == "critic2-empa":
        cube()
        Path("density.cri").write_text("crystal density.cube\nload density.cube\nend\n")
        run("critic2", "density.cri", "density.cro")
        out = Path("density.cro").read_text()
        assert "density.cube" in out and "ERROR" not in out.upper()
    elif name == "skeaf-empa":
        pocket()
        shutil.copy(FIXTURES / "config.in", "config.in")
        run("skeaf", "-rdcfg")
        frequencies = Path("results_long.out").read_text()
        orbits = [
            float(v) for v in re.findall(r"Freq\.\s*=\s*([\d.]+) kT", frequencies)
        ]
        assert orbits and max(orbits) > 0
        result["max_frequency_kT"] = max(orbits)
    elif name == "ppafm-empa":
        Path("params.ini").write_text("# PPAFM CLI smoke test\n")
        for tool in (
            "ppafm-generate-ljff",
            "ppafm-generate-elff",
            "ppafm-relaxed-scan",
            "ppafm-plot-results",
        ):
            assert "usage:" in run(tool, "--help").lower()
        Path("params.ini").write_text(
            "gridN 8 8 8\ngridA 8 0 0\ngridB 0 8 0\ngridC 0 0 8\n"
        )
        Path("geom.xyz").write_text("1\ncarbon probe fixture\nC 3.7 3.6 3.5\n")
        run("ppafm-generate-ljff", "-i", "geom.xyz", "-f", "xsf", "--noPBC")
        field = Path("FFLJ_z.xsf").read_text().split("BEGIN_DATAGRID_3D", 1)[1]
        values = [
            float(value)
            for line in field.split("END_DATAGRID_3D", 1)[0].splitlines()[6:]
            for value in line.split()
        ]
        assert (
            len(values) >= 8**3
            and all(map(math.isfinite, values))
            and max(values) > min(values)
        )
        result["force_grid_values"] = len(values)
        launcher = prefix / "bin/run_ppafm.sh"
        assert Path(shutil.which("run_ppafm.sh")) == launcher
        subprocess.run(["bash", "-n", str(runtime / "bin/run_ppafm.sh")], check=True)
    elif name == "phonopy-empa":
        subprocess.run(
            [runtime / "bin/python", "-I", str(FIXTURES / "phonopy-input.py")],
            check=True,
        )
        Path("aiida.in").write_text(
            "FORCE_CONSTANTS = READ\nFC_FORMAT = HDF5\nQPOINTS = 0 0 0\n"
        )
        run("phonopy-aiida", "aiida.in")
        out = Path("qpoints.yaml").read_text()
        modes = sorted(float(v) for v in re.findall(r"frequency:\s*([+\-\d.eE]+)", out))
        assert (
            len(modes) == 6 and max(map(abs, modes[:3])) < 1e-5 and modes[3] > 1.0
        ), modes
        assert modes[-1] - modes[3] < 1e-5
        result["gamma_THz"] = modes
    elif name == "cubehandler-empa":
        cube()
        run("cubehandler", "--help")
        run(
            "cubehandler-render",
            "render",
            "density.cube",
            "--orientation",
            *map(str, (20, 0, 0, 0, 0, 20, 0, 0, 0, 0, 20, 0, 0, 0, 0, 1)),
            "--iso",
            "0.1:#FF0000",
            "--format",
            "png",
            "--output",
            "render.png",
            "--width",
            "320",
            "--height",
            "320",
        )
        image = Path("render.png").read_bytes()
        assert image[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(
            ">II", image[16:24]
        ) == (320, 320)
        subprocess.run(
            [
                runtime / "bin/python",
                "-I",
                "-c",
                "from PIL import Image; "
                "im=Image.open('render.png').convert('RGB'); "
                "assert max(b-a for a,b in im.getextrema())>20",
            ],
            check=True,
        )
        result["png_bytes"] = len(image)
    elif name == "pythtb-worker":
        identity = json.loads(run("empa-tb-worker", "--manifest"))
        assert (
            identity["engine_sha256"]
            == "3e19ed6e153c5678687e7ab2b2e240f52b0ac620655ff03a30848f92c049fca3"
        )
        request = {
            "protocol": identity["protocol"],
            "engine_sha256": identity["engine_sha256"],
            "atoms": {
                "numbers": [6, 6],
                "positions": [[0, 0, 0], [1.42, 0, 0]],
                "cell": [[2.84, 0, 0], [0, 12, 0], [0, 0, 12]],
                "pbc": [False] * 3,
            },
            "hoppings": [-2.7],
            "shell_tol": 0.12,
            "distance_tol": 0.08,
            "U": None,
            "scf_tol": 1e-8,
            "scf_max_iter": 300,
            "n_kpts": 11,
            "k_path": "G X G",
        }
        Path("request.json").write_text(json.dumps(request))
        run("empa-tb-worker", "request.json", "result.npz")
        subprocess.run(
            [
                runtime / "runtime/bin/python",
                "-I",
                "-c",
                "import numpy as np; "
                "e=np.load('result.npz')['band_energies'].ravel(); "
                "np.testing.assert_allclose(np.sort(e),[-2.7,2.7],atol=1e-10)",
            ],
            check=True,
        )
    else:
        message = f"Unknown provider {name}"
        raise ValueError(message)
    return dict(provider=name, prefix=str(prefix), commands=checked, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider")
    parser.add_argument("prefix", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run the checks without Python optimization.")
    prefix = args.prefix.resolve(strict=True)
    spec = json.loads((prefix / ".spack/spec.json").read_text())["spec"]["nodes"][0]
    if spec["name"] != args.provider:
        message = "Wrong Spack provider for this prefix"
        raise SystemExit(message)
    with tempfile.TemporaryDirectory() as directory:
        os.chdir(directory)
        try:
            receipt = verify(args.provider, prefix)
        finally:
            os.chdir(FIXTURES)
    print(json.dumps(receipt))
