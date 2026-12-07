from pathlib import Path

from spack.package import Executable, Package, depends_on, version


class OrcaHelpers(Package):
    """ORCA app storage and Dyson dispatchers, including the compact output parser."""

    homepage = "https://github.com/nanotech-empa/aiidalab-orca"
    git = "https://github.com/nanotech-empa/aiidalab-alps-files.git"

    # The catalog snapshot fixes the installer and every source and wheel hash.
    version("2026.12.0", commit="c07ba40c4fec15854438585b1e3bfb48c3e98277")
    depends_on("python@3.12", type=("build", "run"))

    def install(self, spec, prefix):
        source = Path(self.stage.source_path)
        root = Path(str(prefix))
        python = Executable(str(spec["python"].prefix.bin.python3))
        python(
            str(source / "scripts/install-local-runtime.py"),
            "--recipe",
            str(source / "runtime-recipes/tigu/helpers.json"),
            "--prefix",
            str(root / "runtime"),
            "--execute",
        )
        # Keep the worker's isolated Python and libraries out of the module PATH.
        (root / "bin").mkdir(exist_ok=True)
        for name in ("orca-tools", "orca-dyson"):
            (root / "bin" / name).symlink_to(f"../runtime/bin/{name}")
