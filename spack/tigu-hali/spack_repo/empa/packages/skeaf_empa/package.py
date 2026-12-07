from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class SkeafEmpa(CondaRuntime):
    """SKEAF extremal Fermi-surface orbit finder."""

    version("1.3.0", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "skeaf"
    commands = {
        "skeaf": "skeaf",
    }
