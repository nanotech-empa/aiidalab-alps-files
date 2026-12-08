# Copyright Spack Project Developers. See COPYRIGHT file for details.
# SPDX-License-Identifier: (Apache-2.0 OR MIT)

"""SIESTA 5.4.2 additions to the kit's pinned builtin recipe."""

from spack.package import depends_on, patch
from spack_repo.builtin.packages.siesta.package import (
    CMakeBuilder as BuiltinCMakeBuilder,
)
from spack_repo.builtin.packages.siesta.package import Siesta as BuiltinSiesta


class Siesta(BuiltinSiesta):
    """CPU SIESTA with the shared site MPI, NetCDF and libxc interfaces."""

    depends_on("libxc+fortran", when="@5.4.2")
    depends_on("pkgconfig", type="build", when="@5.4.2")

    # Upstream workaround added after the kit's builtin revision was frozen.
    # https://gitlab.com/siesta-project/siesta/-/merge_requests/557
    patch(
        "https://gitlab.com/siesta-project/siesta/-/commit/"
        "bb6d7f5493c19078ecc236cf36b8672eeaf228c8.diff",
        sha256="b98931c3cf945b0e7cf03f761bb34fce58d08dc1fc71087bb5722568470ca4f5",
        when="@5.4.2 %gcc@14.1:14.4,15.1:15.3,16.1:16.2",
    )


class CMakeBuilder(BuiltinCMakeBuilder):
    def cmake_args(self):
        return super().cmake_args() + [
            self.define("SIESTA_WITH_NETCDF", True),
            self.define("SIESTA_WITH_LIBXC", True),
            self.define("SIESTA_WITH_FLOOK", False),
            self.define("SIESTA_WITH_HOST_OPTIMIZATION", False),
        ]
