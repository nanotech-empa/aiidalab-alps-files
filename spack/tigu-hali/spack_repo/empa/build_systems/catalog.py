"""Build one EMPA site runtime from its reviewed Tigu lock and installer."""

import os
import shlex
from pathlib import Path

from spack.package import Executable, Package, depends_on, resource


class CatalogRuntime(Package):
    homepage = "https://github.com/nanotech-empa/aiidalab-alps-files"
    git = homepage + ".git"
    depends_on("python@3.12", type=("build", "run"))

    installer = "install-local-runtime.py"
    uses_mamba = False

    def install(self, spec, prefix):
        source = Path(self.stage.source_path)
        root = Path(str(prefix))
        python = Executable(str(spec["python"].prefix.bin.python3))
        if self.uses_mamba:
            tools = source / "build-tools"
            (tools / "micromamba").chmod(0o755)
            python.add_default_env("PATH", str(tools) + os.pathsep + os.environ["PATH"])
        if self.installer == "apply-local-pythtb.py":
            python.add_default_env("PYTHONPATH", str(source / "worker-source"))
        runtime = root / "runtime"
        python(
            str(source / "scripts" / self.installer),
            "--recipe",
            str(source / "runtime-recipes/tigu" / (self.recipe + ".json")),
            "--prefix",
            str(runtime),
            "--execute",
        )
        (root / "bin").mkdir(exist_ok=True)
        for name, target in self.commands.items():
            executable = runtime / "bin" / target
            if not executable.is_file() or not os.access(executable, os.X_OK):
                message = f"Missing executable {executable}"
                raise RuntimeError(message)
            # Preserve venv identity and scripts that resolve adjacent files.
            wrapper = root / "bin" / name
            wrapper.write_text(
                "#!/bin/sh\nexec " + shlex.quote(str(executable)) + ' "$@"\n'
            )
            wrapper.chmod(0o755)


class CondaRuntime(CatalogRuntime):
    uses_mamba = True
    resource(
        name="micromamba",
        url="https://github.com/mamba-org/micromamba-releases/releases/download/"
        "2.10.0-0/micromamba-linux-64",
        sha256="701f39c06f8e6a670a0e186c8479b9e5c0502a2f0cda6cef65d83bdd2875e8bd",
        expand=False,
        destination="build-tools",
        placement={"micromamba-linux-64": "micromamba"},
    )
