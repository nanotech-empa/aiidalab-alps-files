from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class Cp2kSpm(CondaRuntime):
    """CP2K MPI and the four SPM workflow commands."""

    version("2026.2", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "cp2k"
    commands = {
        "cp2k.psmp": "cp2k.psmp",
        "cp2k-mpirun": "mpirun",
        "cp2k-stm-sts-wfn": "cp2k-stm-sts-wfn",
        "cp2k-overlap-from-wfns": "cp2k-overlap-from-wfns",
        "cp2k-overlap-to-sparse-npz": "cp2k-overlap-to-sparse-npz",
        "cp2k-unfold-wfn-sparse-mpi": "cp2k-unfold-wfn-sparse-mpi",
    }

    def setup_run_environment(self, env):
        env.set("CP2K_DATA_DIR", str(self.prefix.runtime.share.cp2k.data))
