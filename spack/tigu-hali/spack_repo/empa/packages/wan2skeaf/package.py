from spack.package import version
from spack_repo.empa.build_systems.catalog import CatalogRuntime


class Wan2skeaf(CatalogRuntime):
    """Wannier-interpolated Fermi surface conversion."""

    version("0.2.1", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "conversion"
    commands = {
        "wan2skeaf": "wan2skeaf",
    }
