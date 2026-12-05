from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class BaderEmpa(CondaRuntime):
    """Bader charge analysis."""

    version("1.0.5", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "bader"
    commands = {
        "bader": "bader",
    }
