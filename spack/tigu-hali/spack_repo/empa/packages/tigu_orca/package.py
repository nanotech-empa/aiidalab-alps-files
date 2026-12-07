from spack.package import InstallError, Package, depends_on, redistribute, version


class TiguOrca(Package):
    """The site-licensed Tigu ORCA distribution and its matching MPI."""

    has_code = False
    redistribute(source=False, binary=False)
    version("6.1.1")
    depends_on("openmpi@=4.1.1", type="run")

    def install(self, spec, prefix):
        message = "Prepare the licensed distribution with prepare-site.py."
        raise InstallError(message)

    def setup_run_environment(self, env):
        mpi = self.spec["openmpi"].prefix
        env.prepend_path("PATH", self.prefix)
        env.prepend_path("PATH", mpi.bin)
        env.prepend_path("LD_LIBRARY_PATH", self.prefix)
        env.prepend_path("LD_LIBRARY_PATH", mpi.lib)
