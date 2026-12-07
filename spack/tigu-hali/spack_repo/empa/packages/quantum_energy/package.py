from pathlib import Path

from spack.package import Executable, Package, depends_on, version


class QuantumEnergy(Package):
    """ORCA app's CPU circuit generator, Qiskit simulator and PySCF solvers."""

    homepage = "https://github.com/nanotech-empa/aiidalab-orca"
    git = "https://github.com/nanotech-empa/aiidalab-alps-files.git"

    # The catalog snapshot fixes the installer and every source and wheel hash.
    version("2026.12.0", commit="15eeba99822a48dd4c8b737c4b2c8b53015bcb37")
    depends_on("python@3.12", type=("build", "run"))

    def install(self, spec, prefix):
        source = Path(self.stage.source_path)
        root = Path(str(prefix))
        python = Executable(str(spec["python"].prefix.bin.python3))
        python(
            str(source / "scripts/install-local-runtime.py"),
            "--recipe",
            str(source / "runtime-recipes/tigu/quantum.json"),
            "--prefix",
            str(root / "runtime"),
            "--execute",
        )
        # Keep the worker's isolated Python and libraries out of the module PATH.
        (root / "bin").mkdir(exist_ok=True)
        (root / "bin/quantum-energy").symlink_to("../runtime/bin/quantum-energy")
