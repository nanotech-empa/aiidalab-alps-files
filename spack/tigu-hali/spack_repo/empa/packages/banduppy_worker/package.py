from spack.package import version
from spack_repo.empa.build_systems.catalog import CatalogRuntime


class BanduppyWorker(CatalogRuntime):
    """BandUPpy unfolding interpreter."""

    version("1.0.0", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "banduppy"
    commands = {
        "banduppy-python": "python",
    }
