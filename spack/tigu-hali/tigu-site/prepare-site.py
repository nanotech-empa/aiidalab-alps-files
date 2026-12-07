"""Stage the site-licensed Tigu programs and configure Spack to use them."""

import argparse
import fcntl
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import NoReturn


def fail(message: str) -> NoReturn:
    raise ValueError(message)


def check_programs(root, names):
    for name in names:
        program = root / name
        with program.open("rb") as stream:
            header = stream.read(20)
        if (
            not os.access(program, os.X_OK)
            or header[:6] != b"\x7fELF\x02\x01"
            or header[18:20] != b"\x3e\x00"
        ):
            fail(f"Expected a Linux x86-64 executable at {program}")


def place_tree(source, target):
    if target.is_symlink():
        fail(f"Expected a physical installation directory at {target}")
    if source == target:
        return  # The site may install from its original media at the final path.
    if source in target.parents or target in source.parents:
        fail(f"Overlapping installation paths: {source} and {target}")
    # Absolute links into the previous tree break after it is retired. Escaping
    # relative links may change meaning at the new location.
    for link in source.rglob("*"):
        if link.is_symlink():
            value = Path(os.readlink(link))
            resolved = link.resolve(strict=True)
            old_tree = resolved == source or source in resolved.parents
            new_link = target / link.parent.relative_to(source) / value
            if (value.is_absolute() and old_tree) or (
                not old_tree and new_link.resolve() != resolved
            ):
                fail(
                    f"Link would depend on the old installation or change target: "
                    f"{link} -> {value}"
                )
    rsync = ["rsync", "-aHAX", "--super", "--numeric-ids"]

    def verify(directory):
        # --delete with --dry-run only reports surplus destination files.
        report = subprocess.check_output(
            [
                *rsync,
                "--dry-run",
                "--delete",
                "--checksum",
                "--itemize-changes",
                str(source) + "/",
                str(directory) + "/",
            ],
            text=True,
        )
        if report:
            fail(f"Installation differs from {source}: {directory}\n{report}")

    if target.exists():
        verify(target)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as stage:
        tree = Path(stage) / "payload"
        subprocess.run([*rsync, str(source) + "/", str(tree) + "/"], check=True)
        verify(tree)
        tree.rename(target)


def prepare(root, repo, orca_source, gaussian_source, mpi):
    root = root.resolve(strict=True)  # Provisioned by the site with its access rules.
    if root == Path("/"):
        fail("Select a dedicated site software directory")
    for vendor in ("orca", "gaussian"):
        if not (root / vendor).is_dir():
            fail(f"Provision {root / vendor} with the site's licensed access rules")
    repo = repo.resolve(strict=True)
    mpi = mpi.resolve(strict=True)
    orca = root / "orca/6.1.1"
    gaussian = root / "gaussian/16"
    for path in (orca, gaussian / "g16", root / "spack-env"):
        if path.resolve() != path:
            fail(f"Expected a physical installation path: {path}")
    for name in ("tigu_orca", "tigu_gaussian"):
        if not (repo / "packages" / name / "package.py").is_file():
            fail(f"The shared EMPA repo at {repo} lacks {name}")
    orca_source = orca_source.resolve(strict=True)
    gaussian_source = gaussian_source.resolve(strict=True)
    check_programs(orca_source, ("orca", "orca_plot", "orca_2json"))
    check_programs(gaussian_source, ("g16",))
    version = subprocess.check_output([mpi / "bin/mpirun", "--version"], text=True)
    if not re.search(r"\bOpen (?:MPI|RTE)\)?\s+4\.1\.1(?:\s|$)", version):
        fail(f"Expected Open MPI 4.1.1 at {mpi}")
    template = Path(__file__).with_name("spack.yaml.in").read_text()
    paths = {"EMPA_REPO": repo, "MPI": mpi, "ORCA": orca, "GAUSSIAN": gaussian}
    manifest = re.sub(r"@(\w+)@", lambda m: json.dumps(str(paths[m[1]])), template)
    environment = root / "spack-env"
    destination = environment / "spack.yaml"
    lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if destination.is_symlink() or (
            destination.exists() and destination.read_text() != manifest
        ):
            fail(f"Preserving different Spack configuration at {destination}")
        place_tree(orca_source, orca)
        place_tree(gaussian_source, gaussian / "g16")
        environment.mkdir(exist_ok=True)
        if not destination.exists():
            with tempfile.NamedTemporaryFile(
                mode="w", dir=environment, delete=False
            ) as pending:
                pending.write(manifest)
            os.chmod(pending.name, 0o644)
            os.replace(pending.name, destination)
    finally:
        os.close(lock)
    return environment


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-root", dest="root", required=True, type=Path)
    parser.add_argument("--empa-repo", dest="repo", required=True, type=Path)
    parser.add_argument(
        "--orca-source", type=Path, default=Path("/store/amsp/ORCA_6_1_1")
    )
    parser.add_argument("--gaussian-source", type=Path, default=Path("/opt/g16_avx2"))
    parser.add_argument(
        "--orca-mpi", dest="mpi", type=Path, default=Path("/opt/openmpi-4.1.1")
    )
    try:
        print(prepare(**vars(parser.parse_args())))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
