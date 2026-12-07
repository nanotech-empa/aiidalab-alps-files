import shlex
from pathlib import Path

from spack.package import version
from spack_repo.empa.build_systems.catalog import CondaRuntime


class PhonopyEmpa(CondaRuntime):
    """Phonopy lattice dynamics."""

    version("4.10.0", commit="078ede3209e5f6c9f0f0b24b47c538e05888de41")
    recipe = "phonopy"
    commands = {
        "phonopy": "phonopy",
        "phonopy-init": "phonopy-init",
    }

    def install(self, spec, prefix):
        super().install(spec, prefix)
        # aiida-phonopy supplies a positional config file and phonopy.yaml.
        # Phonopy 4 interprets a positional file as structural YAML.
        root = Path(str(prefix))
        program = shlex.quote(str(root / "runtime/bin/phonopy"))
        adapter = root / "bin/phonopy-aiida"
        adapter.write_text(
            "#!/bin/sh\n"
            'if [ "$#" -ne 1 ]; then echo "Expected an AiiDA input file" >&2; '
            "exit 2; fi\n"
            f'exec {program} --config "$1" phonopy.yaml\n'
        )
        adapter.chmod(0o755)
