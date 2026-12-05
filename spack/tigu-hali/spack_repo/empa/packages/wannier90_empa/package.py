from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class Wannier90Empa(CondaRuntime):
    """Wannier90 v4 and its matching MPI launcher."""

    version("4.0.3", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "wannier90"
    commands = {
        "wannier90.x": "wannier90.x",
        "wannier90-mpirun": "mpirun",
    }
