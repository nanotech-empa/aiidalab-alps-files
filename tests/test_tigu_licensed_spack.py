import os
import runpy
import shutil
from pathlib import Path

import pytest
import yaml  # type: ignore[import-untyped]

KIT = Path(__file__).resolve().parents[1] / "spack/tigu-hali"
PREPARE = runpy.run_path(str(KIT / "tigu-site/prepare-site.py"))["prepare"]


@pytest.fixture
def layout(tmp_path):
    site = tmp_path / "Tigu site"
    (site / "orca").mkdir(parents=True)
    (site / "gaussian").mkdir()
    orca = tmp_path / "old-orca"
    gaussian = tmp_path / "old-gaussian"
    mpi = tmp_path / "old-mpi"
    for directory, names in (
        (orca, ("orca", "orca_plot", "orca_2json")),
        (gaussian, ("g16",)),
    ):
        directory.mkdir(mode=0o750)
        for name in names:
            path = directory / name
            path.write_bytes(b"\x7fELF\x02\x01" + bytes(12) + b"\x3e\x00")
            path.chmod(0o750)
    (mpi / "bin").mkdir(parents=True)
    launcher = mpi / "bin/mpirun"
    launcher.write_text("#!/bin/sh\necho 'mpirun (Open MPI) 4.1.1'\n")
    launcher.chmod(0o750)
    return site, KIT / "spack_repo/empa", orca, gaussian, mpi


@pytest.mark.skipif(not shutil.which("rsync"), reason="requires Linux rsync")
def test_place_both_trees_repeat_and_refuse_drift(layout):
    site, repo, orca, gaussian, mpi = layout
    (gaussian / "basis").mkdir()
    (gaussian / "basis/H").write_text("fixture")
    (orca / "helper").symlink_to("orca")
    env = PREPARE(*layout)
    new_orca = site / "orca/6.1.1"
    new_gaussian = site / "gaussian/16/g16"
    assert not new_orca.is_symlink() and (new_orca / "helper").readlink() == Path(
        "orca"
    )
    assert (new_gaussian / "basis/H").read_text() == "fixture"
    assert (new_gaussian / "g16").stat().st_mode == (gaussian / "g16").stat().st_mode
    config = yaml.safe_load((env / "spack.yaml").read_text())["spack"]
    assert config["repos"]["empa"] == str(repo)
    pkgs = config["packages"]
    assert pkgs["all"]["buildable"] is False
    assert pkgs["tigu-orca"]["externals"][0]["prefix"] == str(new_orca)
    assert pkgs["tigu-gaussian"]["externals"][0]["prefix"] == str(new_gaussian.parent)
    assert pkgs["openmpi"]["externals"][0]["prefix"] == str(mpi)
    assert PREPARE(*layout) == env
    (new_gaussian / "basis/H").write_text("site edit")
    with pytest.raises(ValueError, match="differs"):
        PREPARE(*layout)
    assert (new_gaussian / "basis/H").read_text() == "site edit"


def test_wrong_mpi_or_escaping_link_aborts_before_publication(layout):
    site, _, orca, _, mpi = layout
    launcher = mpi / "bin/mpirun"
    original = launcher.read_text()
    launcher.write_text(original.replace("4.1.1", "4.1.18"))
    with pytest.raises(ValueError, match="Open MPI 4.1.1"):
        PREPARE(*layout)
    launcher.write_text(original)
    os.symlink(orca / "orca", orca / "points-to-old-orca")
    with pytest.raises(ValueError, match="old installation"):
        PREPARE(*layout)
    assert not (site / "orca/6.1.1").exists()
    assert not (site / "spack-env/spack.yaml").exists()
