"""Exercise one selected public runtime in an empty native Linux runner."""

import argparse
import json
import math
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def cp2k_energy(prefix, work):
    work.mkdir()
    source = """&GLOBAL
  PROJECT h2
  RUN_TYPE ENERGY
&END GLOBAL
&FORCE_EVAL
  METHOD Quickstep
  &DFT
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    POTENTIAL_FILE_NAME POTENTIAL
    &MGRID
      CUTOFF 250
    &END
    &SCF
      EPS_SCF 1.0E-7
    &END
    &XC
      &XC_FUNCTIONAL PBE
      &END
    &END
  &END
  &SUBSYS
    &CELL
      ABC 10 10 10
    &END
    &COORD
      H 5 5 5
      H 5 5 5.74
    &END
    &KIND H
      BASIS_SET DZVP-MOLOPT-GTH
      POTENTIAL GTH-PBE-q1
    &END
  &END
&END
"""
    (work / "h2.inp").write_text(source)
    env = {
        **os.environ,
        "CP2K_DATA_DIR": str(prefix / "share/cp2k/data"),
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "PATH": str(prefix / "bin") + os.pathsep + os.environ["PATH"],
        "LD_LIBRARY_PATH": str(prefix / "lib"),
        "OMPI_MCA_rmaps_base_oversubscribe": "1",
    }
    energies = []
    for ranks in (1, 2):
        result = subprocess.run(
            [
                prefix / "bin/mpirun",
                "-np",
                str(ranks),
                prefix / "bin/cp2k.psmp",
                "-i",
                "h2.inp",
            ],
            cwd=work,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if result.returncode:
            raise RuntimeError(result.stdout[-5000:])
        assert "SCF run converged" in result.stdout
        energies.append(
            float(
                re.findall(r"ENERGY\|[^\n]*?(-\d+\.\d+)\s*$", result.stdout, re.M)[-1]
            )
        )
    assert math.isclose(*energies, abs_tol=1e-7, rel_tol=0), energies
    print("H2 total energies in Hartree (one and two ranks):", energies, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("family")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    config = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())
    values = dict(config["variables"])
    values.update(
        config["localhost_platforms"].get(platform.machine(), {}).get("variables", {})
    )
    recipe = ROOT / "runtime-recipes" / values[f"local_{args.family}_recipe"]
    lock = json.loads(recipe.read_text())
    assert lock["architecture"] == platform.machine()
    prefix = args.directory / "worker"
    command = [
        sys.executable,
        ROOT / "scripts/install-local-runtime.py",
        "--recipe",
        recipe,
        "--prefix",
        prefix,
        "--execute",
    ]
    assert not prefix.exists()
    subprocess.run(command, check=True)
    marker = prefix / "empa-runtime.json"
    before = marker.read_bytes()
    assert json.loads(before)["status"] == "INSTALLED_AND_CHECKED"
    if args.family == "cp2k":
        cp2k_energy(prefix, args.directory / "h2")
    elif args.family == "render":
        subprocess.run(
            [
                prefix / "bin/python",
                "-c",
                "import pyvista as pv; p=pv.Plotter(off_screen=True); p.add_mesh(pv.Sphere()); "
                "im=p.screenshot(return_img=True); assert im.std()>0; p.close()",
            ],
            check=True,
            cwd=args.directory,
            env={
                **os.environ,
                "LD_LIBRARY_PATH": str(prefix / "lib"),
                "EGL_PLATFORM": "surfaceless",
                "VTK_DEFAULT_OPENGL_WINDOW": "vtkEGLRenderWindow",
                "LIBGL_ALWAYS_SOFTWARE": "1",
                "GALLIUM_DRIVER": "llvmpipe",
                "LIBGL_DRIVERS_PATH": str(prefix / "lib/dri"),
                "__EGL_VENDOR_LIBRARY_FILENAMES": str(
                    prefix / "share/glvnd/egl_vendor.d/50_mesa.json"
                ),
            },
        )
    subprocess.run(command, check=True)
    assert before == marker.read_bytes()


if __name__ == "__main__":
    main()
