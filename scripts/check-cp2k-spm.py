"""Check the Python modules shipped by the catalogued CP2K SPM distribution."""

import hashlib
import json
from pathlib import Path

import cp2k_spm_tools
from mpi4py import MPI


# Packages listed by setuptools at cp2k-spm-tools a0e486a. The digest is shared
# by its source tree and installed wheel, regardless of pip's URL metadata.
PACKAGES = (".", "cli", "cp2k_unfolding", "hrstm_tools")
SOURCE_SHA256 = "9ee88abd95dbb6e8c6b51750ed438a5b9e047246fff9f9abf195e199df6faf2a"


def main():
    root = Path(cp2k_spm_tools.__file__).resolve().parent
    hashes = {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for package in PACKAGES
        for path in (root / package).glob("*.py")
    }
    if hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest() != SOURCE_SHA256:
        raise SystemExit(f"CP2K SPM sources in {root} differ from catalog revision a0e486a.")
    if MPI.Get_version()[0] < 3:
        raise SystemExit("The selected CP2K SPM runtime requires MPI 3 or later.")
    print("spm-ready")


if __name__ == "__main__":
    main()
