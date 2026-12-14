"""SIESTA native locks and the cluster verifier share reproducible inputs."""

import hashlib
import json
import runpy
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[1]
VERIFY = runpy.run_path(str(ROOT / "spack/tigu-hali/verify-siesta.py"))


@pytest.mark.parametrize("arch", ["aarch64", "x86_64"])
def test_siesta_locks_share_the_existing_mpi_identity(arch):
    recipe_dir = ROOT / "runtime-recipes"
    siesta = json.loads((recipe_dir / f"siesta-5.4.2-linux-{arch}.json").read_text())
    assert not any(a["name"] == "openmpi" for a in siesta["artifacts"])
    dependency = siesta["runtime_dependencies"]["mpi"]
    provider_path = recipe_dir / dependency["recipe"]
    assert (
        hashlib.sha256(provider_path.read_bytes()).hexdigest()
        == dependency["recipe_sha256"]
    )
    provider = json.loads(provider_path.read_text())
    cp2k = json.loads((recipe_dir / f"cp2k-2026.2-linux-{arch}.json").read_text())
    mpi = next(a for a in provider["artifacts"] if a["name"] == "openmpi")
    assert (
        mpi["sha256"]
        == next(a for a in cp2k["artifacts"] if a["name"] == "openmpi")["sha256"]
    )
    assert provider["architecture"] == siesta["architecture"] == arch


def test_siesta_overlay_includes_its_spack_namespace():
    overlay = ROOT / "spack/tigu-hali/spack_repo/empa"
    config = yaml.safe_load((overlay / "repo.yaml").read_text())
    assert config["repo"]["namespace"] == "empa"
    assert (overlay / "packages/siesta/package.py").is_file()


def test_cluster_pseudos_retain_source_identity():
    directory = ROOT / "spack/tigu-hali/siesta-check"
    source = json.loads((directory / "source.json").read_text())
    assert source["commit"] == "76d04250504638d8edc88a2f915690af9ff3796b"
    for filename, expected in source["sha256"].items():
        assert (
            hashlib.sha256((directory / filename).read_bytes()).hexdigest() == expected
        )
    assert (directory / "LICENSE.aiida-siesta.txt").is_file()


def test_cluster_xml_reader_uses_the_last_energy(tmp_path):
    path = tmp_path / "output.xml"
    path.write_text(
        '<root><property dictRef="siesta:E_KS"><scalar>-1</scalar></property>'
        '<property dictRef="siesta:E_KS"><scalar>-2</scalar></property></root>'
    )
    assert VERIFY["energy_from_xml"](path) == -2
    path.write_text("<root/>")
    with pytest.raises(ValueError, match="No final"):
        VERIFY["energy_from_xml"](path)
