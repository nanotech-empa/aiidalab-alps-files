from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class PpafmEmpa(CondaRuntime):
    """Probe-particle AFM runtime and workflow launcher."""

    version("0.4.1", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "ppafm"
    commands = {
        "ppafm-generate-ljff": "ppafm-generate-ljff",
        "ppafm-generate-elff": "ppafm-generate-elff",
        "ppafm-relaxed-scan": "ppafm-relaxed-scan",
        "ppafm-plot-results": "ppafm-plot-results",
        "run_ppafm.sh": "run_ppafm.sh",
    }
