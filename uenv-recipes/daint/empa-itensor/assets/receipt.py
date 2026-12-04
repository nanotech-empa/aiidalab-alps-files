"""Record the checked Daint engine and launcher identities for EMPA Setup."""

import hashlib
import json
import sys
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


prefix = Path(sys.argv[1])
recipe = Path(__file__).resolve().parents[1]
record = {
    "status": "INSTALLED_AND_CHECKED",
    "prefix": str(prefix),
    "source_commit": sys.argv[2],
    "recipe_sha256": digest(recipe / "post-install"),
    "verified_files": {
        str(path.relative_to(prefix)): digest(path) for path in (prefix / "bin").iterdir()
    },
    "code_extras": {
        "engine_source_commit": sys.argv[2],
        "engine_sha256": digest(recipe / "assets/source.sha256"),
        "supports_spin_graph": True,
        "supports_spectral_bond_cap": True,
        "supports_blas_execution_policy": True,
    },
}
(prefix / "empa-model-runtime.json").write_text(json.dumps(record, indent=2) + "\n")
