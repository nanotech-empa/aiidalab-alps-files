from spack.package import version
from spack_repo.empa.build_systems.catalog import CatalogRuntime


class QePpPython(CatalogRuntime):
    """Serialized QE postprocessing PythonJob interpreter."""

    version("3.12", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "python"
    commands = {
        "qe-pp-python": "python",
    }
