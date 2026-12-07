import hashlib
import json
import runpy
import shlex
import shutil
from pathlib import Path

from spack.package import Executable, Package, depends_on, resource, version


class ItensorSpin(Package):
    """Frozen Model Hamiltonians ground-state and spectrum workers for one node."""

    homepage = "https://github.com/nanotech-empa/aiida-itensor-spin"
    git = "https://github.com/nanotech-empa/aiidalab-alps-files.git"
    engine_commit = "4f7f2f963bacb5e870fc118842004e31609c7c55"
    version("0.4.3.dev0", commit="15eeba99822a48dd4c8b737c4b2c8b53015bcb37")
    resource(
        name="engine-source",
        url=f"{homepage}/archive/{engine_commit}.tar.gz",
        sha256="2703c7285b72d9a6d05d72bedfe2e68039a0982bd26111a725156c5261054a90",
        placement="engine-source",
    )
    resource(
        name="julia-binary",
        url=(
            "https://julialang-s3.julialang.org/bin/linux/x64/1.12/"
            "julia-1.12.6-linux-x86_64.tar.gz"
        ),
        sha256="bbabf3bef19421a9dbd24a767d807606ab85e444323b5a1c73ffe293fa3d079a",
        placement="julia-binary",
    )
    depends_on("python@3.12", type=("build", "run"))

    def install(self, spec, prefix):
        stage = Path(self.stage.source_path)
        root = Path(str(prefix))
        source = root / "remote"
        source.mkdir()
        shutil.copytree(stage / "engine-source/remote/engine", source / "engine")
        names = ("itensor-spin-gs-local", "itensor-spin-segment-local")
        for name in (*names, "run_segment_rank.sh", "segment_progress.jl"):
            shutil.copy2(stage / "engine-source/remote" / name, source / name)
        shutil.move(str(stage / "julia-binary"), root / "julia")
        tools = runpy.run_path(str(stage / "scripts/prepare-itensor-runtime.py"))
        project = source / "engine/ITensor_env"

        def check_project():
            for filename, digest in tools["PROJECT"].items():
                if (
                    hashlib.sha256((project / filename).read_bytes()).hexdigest()
                    != digest
                ):
                    raise ValueError(filename)

        check_project()
        julia = Executable(str(root / "julia/bin/julia"))
        julia.add_default_env("JULIA_DEPOT_PATH", str(root / "depot") + ":")
        julia.add_default_env("JULIA_LOAD_PATH", "@:@stdlib")
        julia.add_default_env("JULIA_CPU_TARGET", "x86-64-v3")
        julia.add_default_env("JULIA_PKG_PRECOMPILE_AUTO", "0")
        julia.add_default_env("JULIA_NUM_PRECOMPILE_TASKS", "2")
        julia.add_default_env("GKSwstype", "100")
        julia(
            "--startup-file=no",
            "--threads=2,0",
            f"--project={project}",
            "-e",
            "using Pkg; Pkg.instantiate(; julia_version_strict=true); "
            "using ITensors, ITensorMPS, JLD2, WignerSymbols, LaTeXStrings, Plots",
        )
        check_project()
        bindir = root / "bin"
        bindir.mkdir()
        python = shlex.quote(str(spec["python"].prefix.bin.python3))
        for name in names:
            launcher = bindir / name
            launcher.write_text(
                "#!/bin/sh\nset -eu\n"
                'root=$(CDPATH= cd -- "$(dirname -- "$(readlink -f -- "$0")")/.." '
                "&& pwd -P)\n"
                'export ITENSOR_SPIN_CASE_ROOT="$root/remote/engine"\n'
                'export ITENSOR_SPIN_JULIA="$root/julia/bin/julia"\n'
                'export JULIA_DEPOT_PATH="$PWD/.itensor-depot:$root/depot:"\n'
                "export JULIA_LOAD_PATH='@:@stdlib' JULIA_PKG_OFFLINE=true "
                "GKSwstype=100\n"
                "export JULIA_CPU_TARGET=x86-64-v3\n"
                f'exec {python} -I "$root/remote/{name}" "$@"\n'
            )
            launcher.chmod(0o755)
        record = {
            "code_extras": {
                "engine_source_commit": self.engine_commit,
                "engine_sha256": tools["engine_identity"](root),
                "supports_spin_graph": True,
                "supports_blas_execution_policy": True,
                "supports_spectral_bond_cap": True,
            },
            "verified_files": {
                f"bin/{name}": hashlib.sha256((bindir / name).read_bytes()).hexdigest()
                for name in names
            },
            "project_files": tools["PROJECT"],
            "julia_version": "1.12.6",
        }
        (root / "empa-model-runtime.json").write_text(
            json.dumps(record, indent=2) + "\n"
        )
