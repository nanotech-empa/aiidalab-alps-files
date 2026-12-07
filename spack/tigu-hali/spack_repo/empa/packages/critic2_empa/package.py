from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class Critic2Empa(CondaRuntime):
    """Critic2 built for the Tigu glibc baseline."""

    version("1.6", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "critic2"
    commands = {
        "critic2": "critic2",
    }
