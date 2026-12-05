from spack.package import resource, version
from spack_repo.empa.build_systems.catalog import CatalogRuntime


class PythtbWorker(CatalogRuntime):
    """PythTB worker built from the pinned application sources."""

    version("2.0.2", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    resource(
        name="frontend",
        git="https://github.com/nanotech-empa/aiidalab-tb.git",
        commit="28b46a7907956c861e693ad4f8065726b66abe4f",
        placement="worker-source",
    )
    installer = "apply-local-pythtb.py"
    recipe = "pythtb"
    commands = {
        "empa-tb-worker": "empa-tb-worker",
    }
