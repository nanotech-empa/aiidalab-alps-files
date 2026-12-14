"""Checked providers are shared and retain their identity across installations."""

import importlib.util
import json
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "shared_installer", Path(__file__).parents[1] / "scripts/install-local-runtime.py"
)
assert SPEC is not None and SPEC.loader is not None
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


@pytest.fixture
def shared(tmp_path, monkeypatch):
    monkeypatch.setattr(installer.platform, "system", lambda: "Linux")
    monkeypatch.setattr(installer.platform, "machine", lambda: "aarch64")
    package = {"name": "openmpi", "version": "5.0.11", "sha256": "a" * 64}
    provider = tmp_path / "mpi.json"
    provider.write_text(
        json.dumps(
            {
                "schema": 1,
                "id": "mpi",
                "kind": "conda",
                "architecture": "aarch64",
                "artifacts": [package],
                "executables": ["bin/mpirun"],
                "checks": [],
            }
        )
    )
    consumer = tmp_path / "consumer.json"
    consumer.write_text(
        json.dumps(
            {
                "schema": 1,
                "id": "consumer",
                "kind": "conda",
                "architecture": "aarch64",
                "artifacts": [],
                "executables": ["bin/consumer"],
                "checks": [],
                "runtime_dependencies": {
                    "mpi": {
                        "recipe": "mpi.json",
                        "recipe_sha256": installer.checksum(provider),
                        "prefix_name": "shared-mpi",
                        "candidates": ["existing-code"],
                        "package": package,
                        "verified_files": ["bin/mpirun", "lib/libmpi.so"],
                    }
                },
                "launchers": {"bin/consumer": "MPI=@MPI_PREFIX@\n"},
            }
        )
    )
    installed = []

    def install_packages(recipe, prefix, env, log, work):
        installed.append((recipe["id"], prefix))
        (prefix / "bin").mkdir(parents=True)
        if recipe["id"] == "mpi":
            (prefix / "bin/mpirun").write_text("#!/bin/sh\nexit 0\n")
            (prefix / "bin/mpirun").chmod(0o755)
            (prefix / "lib").mkdir()
            (prefix / "lib/libmpi.so").write_bytes(b"matching-mpi-library")
        else:
            text = recipe["launchers"]["bin/consumer"]
            assert "@MPI_PREFIX@" not in text
            assert (
                "shared-mpi/lib" in env["LD_LIBRARY_PATH"]
                or "existing-code/lib" in env["LD_LIBRARY_PATH"]
            )
            (prefix / "bin/consumer").write_text(text)
            (prefix / "bin/consumer").chmod(0o755)

    monkeypatch.setattr(installer, "install_packages", install_packages)
    monkeypatch.setattr(installer, "verify", lambda *a, **k: None)
    return provider, consumer, installed


def test_two_consumers_install_only_one_mpi(shared, tmp_path):
    _, recipe, installed = shared
    first = installer.install(recipe, tmp_path / "first", True)
    second = installer.install(recipe, tmp_path / "second", True)
    assert [name for name, _ in installed] == ["mpi", "consumer", "consumer"]
    assert first["runtime_dependencies"] == second["runtime_dependencies"]
    assert not (tmp_path / "first/lib/libmpi.so").exists()
    assert not (tmp_path / "second/lib/libmpi.so").exists()


def test_reuses_existing_checked_code_provider(shared, tmp_path):
    provider, recipe, installed = shared
    installer.install(provider, tmp_path / "existing-code", True)
    result = installer.install(recipe, tmp_path / "consumer", True)
    assert result["runtime_dependencies"]["mpi"]["prefix"].endswith("/existing-code")
    assert not (tmp_path / "shared-mpi").exists()
    assert [name for name, _ in installed] == ["mpi", "consumer"]


def test_existing_consumer_keeps_provider_when_another_appears(shared, tmp_path):
    provider, recipe, _ = shared
    installer.install(provider, tmp_path / "existing-code", True)
    first = installer.install(recipe, tmp_path / "consumer", True)
    installer.install(provider, tmp_path / "shared-mpi", True)
    second = installer.install(recipe, tmp_path / "consumer", True)
    assert first["runtime_dependencies"] == second["runtime_dependencies"]


def test_changed_provider_is_rejected_without_replacement(shared, tmp_path):
    _, recipe, _ = shared
    installer.install(recipe, tmp_path / "consumer", True)
    library = tmp_path / "shared-mpi/lib/libmpi.so"
    library.write_bytes(b"changed")
    with pytest.raises(ValueError, match="dependency file changed"):
        installer.install(recipe, tmp_path / "consumer", True)
    assert library.read_bytes() == b"changed"


def test_missing_recorded_provider_is_not_silently_rebound(shared, tmp_path):
    _, recipe, _ = shared
    installer.install(recipe, tmp_path / "consumer", True)
    (tmp_path / "shared-mpi/empa-runtime.json").rename(tmp_path / "saved.json")
    with pytest.raises(ValueError, match="recorded runtime dependency"):
        installer.install(recipe, tmp_path / "consumer", True)


def test_shared_plan_does_not_create_prefixes(shared, tmp_path):
    _, recipe, installed = shared
    result = installer.install(recipe, tmp_path / "consumer")
    assert result["status"] == "PLAN_ONLY"
    assert not installed and not (tmp_path / "shared-mpi").exists()
    assert not (tmp_path / "consumer").exists()


def test_dependency_recipe_change_fails_before_install(shared, tmp_path):
    provider, recipe, installed = shared
    provider.write_text(provider.read_text() + "\n")
    with pytest.raises(ValueError, match="dependency recipe changed"):
        installer.install(recipe, tmp_path / "consumer", True)
    assert not installed
