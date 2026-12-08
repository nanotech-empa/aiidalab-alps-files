"""Check the loaded SIESTA/MPI providers and PSF/PSML runs on a compute node."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree

FIXTURES = Path(__file__).resolve().with_name("siesta-check")


def fail(message):
    raise ValueError(message)


def energy_from_xml(path):
    values = [
        float(scalar.text)
        for prop in ElementTree.parse(path).iter()
        if prop.attrib.get("dictRef") == "siesta:E_KS"
        for scalar in prop
        if scalar.tag.rsplit("}", 1)[-1] == "scalar"
    ]
    if not values:
        fail("No final Kohn-Sham energy in the SIESTA XML output")
    return values[-1]


def verify(prefix, mpi_prefix, mpi_version="5.0.10"):
    prefix, mpi_prefix = prefix.resolve(), mpi_prefix.resolve()
    programs = {"siesta": prefix / "bin/siesta", "mpirun": mpi_prefix / "bin/mpirun"}
    environment = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    for name, executable in programs.items():
        if not executable.is_file() or not os.access(executable, os.X_OK):
            fail(f"Missing {executable}")
        if not executable.resolve().is_relative_to(executable.parents[1]):
            fail(f"{name} leaves the selected prefix")
        if Path(shutil.which(name) or "/missing").resolve() != executable.resolve():
            fail(f"The loaded module does not select {executable}")
    mpi = subprocess.check_output(
        [str(programs["mpirun"]), "--version"], env=environment, text=True
    )
    if mpi_version not in mpi:
        fail("Loaded MPI version differs from the selected environment")
    siesta = subprocess.check_output(
        [str(programs["siesta"]), "--version"], env=environment, text=True
    )
    if "5.4.2" not in siesta:
        fail("The selected executable is not SIESTA 5.4.2")
    linked = subprocess.check_output(
        ["ldd", str(programs["siesta"])], env=environment, text=True
    )
    if "not found" in linked:
        fail("SIESTA has unresolved shared libraries")
    mpi_libraries = re.findall(r"libmpi[^\s]*\s+=>\s+(\S+)", linked)
    if not mpi_libraries or any(
        not Path(p).resolve().is_relative_to(mpi_prefix) for p in mpi_libraries
    ):
        fail("SIESTA resolves MPI outside its selected provider")
    records = []
    for pseudo_format, xc in [("psf", "CA"), ("psml", "PW92")]:
        for ranks in (1, 2):
            with tempfile.TemporaryDirectory(
                prefix=f"siesta-{pseudo_format}-{ranks}-"
            ) as directory:
                work = Path(directory)
                pseudo = FIXTURES / f"Si.{pseudo_format}"
                shutil.copyfile(pseudo, work / pseudo.name)
                inputs = (FIXTURES / "si.fdf").read_text().replace("@XC_AUTHORS@", xc)
                completed = subprocess.run(
                    [
                        str(programs["mpirun"]),
                        "-np",
                        str(ranks),
                        str(programs["siesta"]),
                    ],
                    input=inputs,
                    text=True,
                    cwd=work,
                    env=environment,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=300,
                )
                if (
                    completed.returncode
                    or "SCF cycle converged" not in completed.stdout
                ):
                    raise RuntimeError(completed.stdout[-3000:])
                metadata = {
                    element.attrib["name"]: element.attrib.get("content", "").strip()
                    for element in ElementTree.parse(work / "siesta-check.xml").iter()
                    if element.tag.rsplit("}", 1)[-1] == "metadata"
                    and "name" in element.attrib
                }
                if int(metadata.get("siesta:Nodes", "0")) != ranks:
                    fail("SIESTA did not execute the requested number of MPI ranks")
                records.append(
                    {
                        "format": pseudo_format,
                        "ranks": ranks,
                        "pseudo_sha256": hashlib.sha256(
                            pseudo.read_bytes()
                        ).hexdigest(),
                        "energy_eV": energy_from_xml(work / "siesta-check.xml"),
                    }
                )
        pair = records[-2:]
        if abs(pair[0]["energy_eV"] - pair[1]["energy_eV"]) > 1.0e-7:
            fail(f"{pseudo_format} serial and MPI energies differ")
    return {
        "status": "PASS",
        "siesta": "5.4.2",
        "mpi": mpi_version,
        "prefix": str(prefix),
        "mpi_prefix": str(mpi_prefix),
        "runs": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True, type=Path)
    parser.add_argument("--mpi-prefix", required=True, type=Path)
    parser.add_argument("--mpi-version", default="5.0.10")
    args = parser.parse_args()
    print(json.dumps(verify(args.prefix, args.mpi_prefix, args.mpi_version), indent=2))


if __name__ == "__main__":
    main()
