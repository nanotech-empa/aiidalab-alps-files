"""Fetch the pinned inputs of the Daint build into a new private directory."""

import argparse
import hashlib
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path


def verify(artifact, destination):
    with destination.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != artifact["sha256"]:
            raise ValueError(f"Checksum mismatch: {destination.name}")


def fetch(artifact, destination):
    with urllib.request.urlopen(artifact["url"], timeout=120) as response:
        with destination.open("xb") as stream:
            shutil.copyfileobj(response, stream)
    verify(artifact, destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--verify", action="store_true", help="verify staged inputs offline")
    args = parser.parse_args()
    work = args.directory.resolve()
    if not args.verify:
        work.mkdir(mode=0o700)
    kit = Path(__file__).resolve().parent
    manifest = json.loads((kit / "sources.json").read_text())
    source = manifest["fulqrum"]
    checkout = work / "src"
    git = ["git", "-C", str(checkout)]
    if not args.verify:
        subprocess.run(["git", "init", "-q", str(checkout)], check=True)
        subprocess.run([*git, "remote", "add", "origin", source["repository"]], check=True)
        subprocess.run([*git, "fetch", "--depth=1", "origin", source["commit"]], check=True)
        subprocess.run([*git, "checkout", "--detach", source["commit"]], check=True)
        subprocess.run([*git, "submodule", "update", "--init", "--recursive", "--depth=1"], check=True)
    head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    changes = subprocess.check_output(
        [*git, "status", "--porcelain", "--ignore-submodules=none", "--untracked-files=all"]
    )
    if head != source["commit"] or changes:
        raise ValueError("Build requires the clean pinned source and submodules")
    lines = subprocess.check_output([*git, "submodule", "status", "--recursive"], text=True)
    if any(not line.startswith(" ") for line in lines.splitlines()):
        raise ValueError("Uninitialized or modified submodule")
    submodules = {line.split()[1]: line.split()[0] for line in lines.splitlines()}
    if submodules != source["submodules"]:
        raise ValueError("Submodules differ from the archived build")
    wheels = work / "wheels"
    if not args.verify:
        wheels.mkdir()
    operation = verify if args.verify else fetch
    for artifact in manifest["python_wheels"]:
        operation(artifact, wheels / artifact["file"])
    if {p.name for p in wheels.iterdir()} != {a["file"] for a in manifest["python_wheels"]}:
        raise ValueError("Unexpected artifacts in the offline wheel directory")
    operation(manifest["openblas"], work / "openblas.conda")
    verify({"sha256": manifest["driver_sha256"]}, kit / "fulqrum-run.py")
    verify({"sha256": manifest["archived_inputs"]["env.json"]}, kit / "env.json")
    print(f"Verified {head}, {len(submodules)} submodules, {len(manifest['python_wheels'])} wheels and ILP64 OpenBLAS.")


if __name__ == "__main__":
    main()
