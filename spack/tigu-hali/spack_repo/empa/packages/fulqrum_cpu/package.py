from pathlib import Path

import spack.config
from spack.package import Executable, Package, depends_on, resource, version


class FulqrumCpu(Package):
    """OpenMP Fulqrum and SciPy selected-determinant diagonalization for AiiDA."""

    homepage = "https://github.com/Qiskit/qiskit-fulqrum"
    git = "https://github.com/nanotech-empa/aiidalab-alps-files.git"

    # The primary source pins the native installer, CLI and wheel hashes.
    version("1.0.0rc1", commit="d10541afb160532ea5a15d79bffa009c9cb15dac")
    resource(
        name="fulqrum-source",
        git="https://github.com/Qiskit/qiskit-fulqrum.git",
        commit="b1620add6aeb511944d7cc22ba0626cabe2764e4",
        submodules=True,
        placement="fulqrum-source",
    )
    depends_on("c", type="build")
    depends_on("cxx", type="build")
    depends_on("python@3.12", type=("build", "run"))

    def install(self, spec, prefix):
        root = Path(self.stage.source_path)
        jobs = spack.config.determine_number_of_jobs(parallel=True)
        Executable("bash")(
            str(root / "spack/tigu-hali/fulqrum/install.sh"),
            str(prefix),
            str(root / "fulqrum-source"),
            str(spec["python"].prefix.bin.python3),
            str(jobs),
        )
