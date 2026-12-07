import shlex
from pathlib import Path

from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class CubehandlerEmpa(CondaRuntime):
    """CubeHandler analysis and headless rendering."""

    version("2026.11.16", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "render"
    commands = {
        "cubehandler": "cubehandler",
        "cubehandler-render": "cubehandler-render",
    }

    def install(self, spec, prefix):
        super().install(spec, prefix)
        # Batch jobs can have no desktop runtime directory. Mesa needs writable
        # per-user storage even when rendering through surfaceless EGL.
        root = Path(str(prefix))
        program = shlex.quote(str(root / "runtime/bin/cubehandler-render"))
        wrapper = root / "bin/cubehandler-render"
        wrapper.write_text(
            "#!/bin/sh\nset -eu\n"
            'scratch=$(mktemp -d "${TMPDIR:-/tmp}/cubehandler-xdg-XXXXXXXX")\n'
            "trap 'rm -rf -- \"$scratch\"' EXIT\n"
            f'XDG_RUNTIME_DIR="$scratch" {program} "$@"\n'
        )
