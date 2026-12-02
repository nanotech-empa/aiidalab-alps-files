"""Compose the source-matching native PythTB worker for a native Linux localhost.

Reuse the maintained wheel builder, locked dependencies and receipt owner.
Planning never fetches, builds, installs, registers a Code or runs science.
"""

import argparse
import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Digest of all the files used by the standalone worker in the reviewed client.
# The same files are shipped in ordinary frontend wheels and editable installs.
WORKER_FILES = ("__init__.py", "model.py", "numerics.py", "remote_worker.py", "native_driver.py",
                "remote_wannier.py", "wannier.py", "wannier_io.py")
WORKER_SHA256 = "072adb021cf39f91953900086b22146362bef6e1059c9d8473e8c6eb9a70c139"
SOURCE_DATE_EPOCH = "1795107574"  # reviewed engine in aiidalab-tb 902d3b0
WORKER_PROJECT = """\
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "empa-pythtb-worker"
version = "0.1.0"
requires-python = ">=3.12"
license = {text = "MIT"}
dependencies = ["numpy", "scipy", "ase>=3.24", "pythtb>=2.0"]

[project.scripts]
empa-tb-worker = "aiidalab_tb.native_driver:main"

[tool.setuptools]
packages = ["aiidalab_tb"]
"""


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stage_worker(package, project):
    """Stage exactly the installed worker modules after checking their combined identity."""
    modules = {}
    for name in WORKER_FILES:
        try:
            modules[name] = (package / name).read_bytes()
        except OSError as error:
            raise ValueError(f"Installed PythTB app lacks required worker module {name}.") from error
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in modules.items()}
    identity = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    if identity != WORKER_SHA256:
        raise ValueError("Installed PythTB worker files differ from this catalog. Check the app and catalog revisions.")
    target = project / "aiidalab_tb"
    target.mkdir(parents=True)
    for name, data in modules.items():
        (target / name).write_bytes(data)
    (project / "pyproject.toml").write_text(WORKER_PROJECT)


def prepare(prefix, recipe, execute=False):
    runtime = load("prepare-pythtb-runtime.py")
    result = runtime.prepare(prefix, recipe)
    if not execute or result["status"] == "INSTALLED_AND_CHECKED":
        return result
    installed = importlib.util.find_spec("aiidalab_tb")
    if installed is None or not installed.origin:
        raise ValueError("Install the PythTB frontend before its localhost worker.")
    with tempfile.TemporaryDirectory(prefix="local-pythtb-worker-") as temporary:
        project = Path(temporary) / "project"
        stage_worker(Path(installed.origin).parent, project)
        output = Path(temporary) / "wheel"
        output.mkdir()
        wheel = load("make-pythtb-worker.py").build_wheel(
            project, output, SOURCE_DATE_EPOCH, allow_build_dependencies=True
        )
        return runtime.prepare(prefix, recipe, wheel, hashlib.sha256(wheel.read_bytes()).hexdigest(), True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path, required=True)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    result = prepare(args.prefix, args.recipe, args.execute)
    load("install-local-runtime.py").print_summary(result, args.prefix / "empa-pythtb-runtime.json" if args.execute else None)


if __name__ == "__main__":
    main()
