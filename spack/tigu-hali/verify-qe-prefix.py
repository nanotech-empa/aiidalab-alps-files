"""Verify QE executables inside the installed Spack prefix and emit a TSV receipt."""

import argparse
import json
import os
import sys
from pathlib import Path

MANIFEST = Path(__file__).with_name("qe-7.5-programs.tsv")


def inspect_prefix(prefix, manifest=MANIFEST):
    prefix = prefix.resolve(strict=True)
    root = json.loads((prefix / ".spack/spec.json").read_text())["spec"]["nodes"][0]
    identity = f"{root['name']}@{root['version']}"
    if identity != "quantum-espresso@7.5":
        message = f"Expected Spack quantum-espresso@7.5 in {prefix}, found {identity}"
        raise ValueError(message)
    results = []
    errors = []
    for line in manifest.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        program, _, entry_point = line.split("\t")
        path = prefix / "bin" / program
        try:
            resolved = path.resolve(strict=True)
            if prefix not in resolved.parents:
                errors.append(f"{path} resolves outside the QE prefix: {resolved}")
            elif not resolved.is_file() or not os.access(resolved, os.X_OK):
                errors.append(f"{path} is not an executable file")
            else:
                with resolved.open("rb") as stream:
                    if stream.read(4) != b"\x7fELF":
                        errors.append(f"{path} is not an ELF binary")
                results.append((program, entry_point, str(resolved)))
        except (OSError, RuntimeError) as exc:
            errors.append(f"{path}: {exc}")
    if errors:
        raise ValueError("\n".join(errors))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    try:
        for row in inspect_prefix(parser.parse_args().prefix):
            print(*row, sep="\t")
    except (OSError, ValueError, KeyError, IndexError) as exc:
        sys.exit(str(exc))
