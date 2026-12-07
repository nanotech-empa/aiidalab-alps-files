from spack.package import InstallError, Package, redistribute, version


class TiguGaussian(Package):
    """The licensed Gaussian 16 distribution installed on Tigu."""

    has_code = False
    redistribute(source=False, binary=False)
    version("16")

    def install(self, spec, prefix):
        message = "Prepare the licensed distribution with prepare-site.py."
        raise InstallError(message)

    def setup_run_environment(self, env):
        g16 = self.prefix.g16
        env.set("g16root", self.prefix)
        env.set("GAUSS_EXEDIR", g16)
        env.set("GAUSS_BSDDIR", g16.bsd)
        env.set("GAUSS_ARCHDIR", g16.arch)
        env.set("G16BASIS", g16.basis)
        env.prepend_path("PATH", g16.bsd)
        env.prepend_path("PATH", g16)
        env.prepend_path("LD_LIBRARY_PATH", g16)
