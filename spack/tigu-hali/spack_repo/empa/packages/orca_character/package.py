from pathlib import Path

from spack.package import Executable, Package, depends_on, version


class OrcaCharacter(Package):
    """NumPy worker for the ORCA app's orbital-character CalcJob."""

    homepage = "https://github.com/nanotech-empa/aiidalab-orca"
    git = "https://github.com/nanotech-empa/aiidalab-alps-files.git"

    # The catalog snapshot fixes the installer and every source and wheel hash.
    version("2026.12.0", commit="6b88311107a495e1eef5ed66d2463e9c7706d746")
    depends_on("python@3.12", type=("build", "run"))

    def install(self, spec, prefix):
        source = Path(self.stage.source_path)
        root = Path(str(prefix))
        python = Executable(str(spec["python"].prefix.bin.python3))
        python(
            str(source / "scripts/install-local-runtime.py"),
            "--recipe",
            str(source / "runtime-recipes/tigu/character.json"),
            "--prefix",
            str(root / "runtime"),
            "--execute",
        )
        # Keep the worker's isolated Python and libraries out of the module PATH.
        (root / "bin").mkdir(exist_ok=True)
        (root / "bin/orca-character").symlink_to("../runtime/bin/orca-character")
