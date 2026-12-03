"""Exercise one selected public runtime in an empty native Linux runner."""

import argparse
import json
import math
import os
import platform
import re
import shlex
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def cp2k_energy(prefix, work, code):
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
    env = {**os.environ, "OMPI_MCA_rmaps_base_oversubscribe": "1"}
    prepend = code["prepend_text"].replace("{local_cp2k_prefix}", str(prefix))
    energies = []
    for attempt, ranks in enumerate((1, 2, 2, 2)):
        directory = work / str(attempt)
        directory.mkdir()
        (directory / "h2.inp").write_text(source)
        result = subprocess.run(
            [
                "/bin/bash",
                "-ec",
                prepend + '\nexec mpirun -np "$1" cp2k.psmp -i h2.inp',
                "localhost-cp2k",
                str(ranks),
            ],
            cwd=directory,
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
    assert all(
        math.isclose(energy, -1.165892755244395, abs_tol=1e-7, rel_tol=0)
        for energy in energies
    ), energies
    print("H2 total energies in Hartree (one and two ranks):", energies, flush=True)


def check_spm_codes(prefix, work, codes):
    # Reproduce a notebook-side installation taking precedence over the native copy.
    shadow = work / "notebook-packages"
    shadow.mkdir()
    (shadow / "cp2k_spm_tools.py").write_text("raise RuntimeError('wrong SPM environment')")
    variables = {
        "{local_cp2k_prefix}": str(prefix),
        "{local_spm_bin}": str(prefix / "bin"),
        "{config_files}": str(ROOT),
    }
    for key in ("local_cp2k_unfolding", "local_overlap", "local_sparse_overlap", "local_stm"):
        code = codes[key]
        for check in code["runtime_checks"]:
            cmd = code["prepend_text"] + "\n" + shlex.join(check["arguments"])
            for name, value in variables.items():
                cmd = cmd.replace(name, value)
            output = subprocess.check_output(
                ["/bin/bash", "-ec", cmd], cwd=work, text=True,
                env={**os.environ, "PYTHONPATH": str(shadow)},
            )
            assert check["contains"] in output, (key, output)
        print("Verified", key, flush=True)


def check_incremental_support(directory, components):
    receipts = {}
    for batch in (("bader", "ppafm"), ("wannier90", "skeaf"), ("critic2",)):
        for name in batch:
            prefix = directory / ("support-" + name)
            assert not prefix.exists()
            recipe = ROOT / "runtime-recipes" / components / (name + ".json")
            task = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())["setup_tasks"][f"local_{name}_runtime"]
            script = task["commands"][0]["arguments"][1].replace("{config_files}", str(ROOT))
            command = [sys.executable, script,
                       "--recipe", recipe, "--prefix", prefix, "--execute"]
            subprocess.run(command, check=True)
            marker = prefix / "empa-runtime.json"
            receipts[name] = (command, marker, marker.read_bytes())
        for name, binary in {"critic2": "critic2", "skeaf": "skeaf", "wannier90": "wannier90.x",
                             "phonopy": "phonopy"}.items():
            assert bool(list(directory.glob("support-*/bin/" + binary))) == (name in receipts)
    for command, marker, before in receipts.values():
        subprocess.run(command, check=True)
        assert marker.read_bytes() == before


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
    if args.family == "support":
        check_incremental_support(args.directory, values["local_components_dir"])
        return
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
        check_spm_codes(prefix, args.directory, config["codes"])
        cp2k_energy(prefix, args.directory / "h2", config["codes"]["local_cp2k"])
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
