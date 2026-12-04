import os
from pathlib import Path

from spack.package import Executable, Package, depends_on, resource, version


class Block2Dmrg(Package):
    """Official Block2 release and the block2main adapter used by the ORCA app."""

    homepage = "https://github.com/block-hczhai/block2-preview"
    git = "https://github.com/nanotech-empa/aiidalab-alps-files.git"

    version("0.5.4", commit="15eeba99822a48dd4c8b737c4b2c8b53015bcb37")
    resource(
        name="micromamba",
        url="https://github.com/mamba-org/micromamba-releases/releases/download/"
        "2.10.0-0/micromamba-linux-64",
        sha256="701f39c06f8e6a670a0e186c8479b9e5c0502a2f0cda6cef65d83bdd2875e8bd",
        expand=False,
        destination="build-tools",
        placement={"micromamba-linux-64": "micromamba"},
    )
    depends_on("python@3.12", type="build")

    def install(self, spec, prefix):
        source = Path(self.stage.source_path)
        tools = source / "build-tools"
        (tools / "micromamba").chmod(0o755)
        root = Path(str(prefix))
        python = Executable(str(spec["python"].prefix.bin.python3))
        python.add_default_env("PATH", str(tools) + os.pathsep + os.environ["PATH"])
        python(
            str(source / "scripts/install-local-runtime.py"),
            "--recipe",
            str(source / "runtime-recipes/tigu/block2.json"),
            "--prefix",
            str(root / "runtime"),
            "--execute",
        )
        (root / "bin").mkdir(exist_ok=True)
        (root / "bin/block2main").symlink_to("../runtime/bin/block2main")
