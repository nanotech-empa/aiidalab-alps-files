"""Contract of the first shared Spack environment and its native host checks."""

import json
import runpy
import shutil
import sys
from pathlib import Path

import pytest
import yaml  # type: ignore[import-untyped]

KIT = Path(__file__).resolve().parents[1] / "spack" / "tigu-hali"
check_host = runpy.run_path(str(KIT / "check-host.py"))["check_host"]
inspect_prefix = runpy.run_path(str(KIT / "verify-qe-prefix.py"))["inspect_prefix"]

# Linux flags on an x86-64-v3 host, with no AVX-512 or Intel vendor requirement.
FLAGS = (
    "lm cmov cx8 fpu fxsr mmx sse sse2 cx16 lahf_lm popcnt pni ssse3 sse4_1 "
    "sse4_2 avx avx2 bmi1 bmi2 f16c fma movbe xsave abm"
)


@pytest.mark.parametrize(
    "site,version", [("build", "2.31"), ("tigu", "2.31"), ("hali", "2.36")]
)
def test_supported_hosts(site, version):
    record = check_host(site, "Linux", "x86_64", "glibc " + version, "flags : " + FLAGS)
    assert record["target"] == "x86_64_v3"
    assert record["site"] == site


def test_hali_with_a_weaker_core_is_rejected():
    info = "flags : " + FLAGS + "\nflags : " + FLAGS.replace("avx2", "")
    with pytest.raises(ValueError, match="avx2"):
        check_host("hali", "Linux", "x86_64", "glibc 2.36", info)


@pytest.mark.parametrize(
    "role,machine,version",
    [
        ("build", "x86_64", "2.36"),
        ("tigu", "x86_64", "2.28"),
        ("hali", "aarch64", "2.31"),
    ],
)
def test_incompatible_host(role, machine, version):
    with pytest.raises(ValueError):
        check_host(role, "Linux", machine, "glibc " + version, "flags : " + FLAGS)


def test_qe_has_one_versioned_provider_and_shared_modules():
    env = yaml.safe_load((KIT / "spack.yaml").read_text())["spack"]
    assert env["specs"] == [
        "quantum-espresso@=7.5+mpi build_system=cmake ^openmpi@=5.0.10"
    ]
    assert env["packages"]["all"]["require"] == ["target=x86_64_v3"]
    assert env["concretizer"]["reuse"] is False
    assert env["config"]["install_tree"]["root"] == "$env/store"
    assert env["modules"]["default"]["roots"]["tcl"] == "$env/modulefiles"


def test_qe_distribution_and_aiida_entry_points():
    rows = [
        line.split("\t")
        for line in (KIT / "qe-7.5-programs.tsv").read_text().splitlines()
        if line and not line.startswith("#")
    ]
    assert len({row[0] for row in rows}) == len(rows) == 103
    codes = {exe: plugin for exe, _, plugin in rows if plugin != "-"}
    names = (
        "pw projwfc dos cp epw matdyn neb open_grid ph pp pw2gw pw2wannier90 q2r hp"
    ).split()
    assert codes == {
        **{f"{name}.x": f"quantumespresso.{name}" for name in names},
        "xspectra.x": "xspec.xspectra",
    }


def test_prefix_check_ignores_old_modules(tmp_path, monkeypatch):
    prefix = tmp_path / "qe"
    binary = prefix / "bin/pw.x"
    binary.parent.mkdir(parents=True)
    old_module = tmp_path / "previous/bin"
    old_module.mkdir(parents=True)
    shutil.copy2(sys.executable, old_module / "pw.x")
    monkeypatch.setenv("PATH", str(old_module))
    manifest = tmp_path / "programs.tsv"
    manifest.write_text("pw.x\tPW\tquantumespresso.pw\n")
    with pytest.raises(FileNotFoundError, match="spec.json"):
        inspect_prefix(prefix, manifest)
    (prefix / ".spack").mkdir()
    spec = {"spec": {"nodes": [{"name": "quantum-espresso", "version": "7.5"}]}}
    (prefix / ".spack/spec.json").write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="pw.x"):
        inspect_prefix(prefix, manifest)
    binary.symlink_to(old_module / "pw.x")
    with pytest.raises(ValueError, match="outside the QE prefix"):
        inspect_prefix(prefix, manifest)
    binary.unlink()
    shutil.copy2(old_module / "pw.x", binary)
    assert inspect_prefix(prefix, manifest) == [
        ("pw.x", "quantumespresso.pw", str(binary))
    ]


def test_quantum_provider_uses_catalog_lock_and_exposes_one_worker():
    import hashlib

    env = yaml.safe_load((KIT / "spack.yaml").read_text())["spack"]
    assert env["repos"]["empa"] == "$env/spack_repo/empa"
    assert env["modules"]["default"]["tcl"]["quantum-energy"]["autoload"] == "none"
    lock = KIT.parents[1] / "runtime-recipes/tigu/quantum.json"
    assert hashlib.sha256(lock.read_bytes()).hexdigest() == (
        "e8c8ef1452ea4bd1f6f565c257ed9ef112244ded9061e25d1cc2c8cd9998c4ea"
    )
    recipe = json.loads(lock.read_text())
    assert recipe["architecture"] == "x86_64" and recipe["python"] == [3, 12]
    assert set(recipe["executables"]) == {"bin/python", "bin/quantum-energy"}
    worker_sha = runpy.run_path(str(KIT / "verify-quantum-energy.py"))["SOURCE_SHA"]
    assert any(worker_sha in arg for check in recipe["checks"] for arg in check)


def test_fulqrum_compares_ci_vectors_by_key_and_rejects_shifted_energies(tmp_path):
    import numpy as np

    check = runpy.run_path(str(KIT / "verify-fulqrum.py"))
    integrals, determinants, reference = check["synthetic_inputs"](tmp_path)
    keys, energies, vectors = reference
    shuffled = [2, 0, 1]
    result = {
        "backend": "cpu",
        "fulqrum": "1.0.0rc1",
        "ranks": 1,
        "devices": [],
        "dimension": 3,
        "hamiltonian_sha256": check["digest"](integrals),
        "determinants_sha256": check["digest"](determinants),
        "residual_hartree": [0, 0],
    }

    def write(e, v):
        np.savez(
            tmp_path / "states.npz",
            determinant_uint64=keys[shuffled].astype("uint64"),
            ci_vectors=v[shuffled],
            energies_hartree=e,
        )
        (tmp_path / "result.json").write_text(
            json.dumps({**result, "energies_hartree": e.tolist()})
        )

    write(energies, vectors * [-1, 1])
    assert (
        check["verify"](tmp_path, integrals, determinants, reference)["dimension"] == 3
    )
    write(energies + 1e-6, vectors)
    with pytest.raises(AssertionError):
        check["verify"](tmp_path, integrals, determinants, reference)
    write(energies, vectors[:, ::-1])
    with pytest.raises(AssertionError):
        check["verify"](tmp_path, integrals, determinants, reference)


def test_itensor_reference_compares_spectral_values_and_grid():
    verify = runpy.run_path(str(KIT / "verify-itensor.py"))
    reference = verify["spectrum"](KIT / "itensor-check/reference-daint.tsv")
    assert verify["compare_spectra"](reference, reference) == 0
    changed = reference.copy()
    key = next(iter(changed))
    changed[key] += 1e-3
    with pytest.raises(ValueError, match="Spectrum differs"):
        verify["compare_spectra"](changed, reference)
    changed.pop(key)
    with pytest.raises(ValueError, match="grid differs"):
        verify["compare_spectra"](changed, reference)


def test_site_provider_roots_have_independent_modules_and_pinned_inputs():
    import ast

    specs = (KIT / "provider-specs.txt").read_text().splitlines()
    assert len(set(specs)) == len(specs) == 12
    modules = yaml.safe_load((KIT / "spack.yaml").read_text())["spack"]["modules"][
        "default"
    ]["tcl"]
    for spec in specs:
        name, version = spec.removeprefix("empa.").split("@=")
        package = (
            KIT / "spack_repo/empa/packages" / name.replace("-", "_") / "package.py"
        )
        cls = next(
            node
            for node in ast.parse(package.read_text()).body
            if isinstance(node, ast.ClassDef)
        )
        attrs = {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in cls.body
            if isinstance(node, ast.Assign)
        }
        lock = json.loads(
            (
                KIT.parents[1] / "runtime-recipes/tigu" / (attrs["recipe"] + ".json")
            ).read_text()
        )
        assert lock["architecture"] == "x86_64"
        assert cls.bases[0].id == (
            "CondaRuntime" if lock["kind"] == "conda" else "CatalogRuntime"
        )
        assert modules[name]["autoload"] == "none"
        pin = next(
            node.value
            for node in cls.body
            if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and node.value.func.id == "version"
        )
        assert pin.args[0].value == version
        assert len(pin.keywords[0].value.value) == 40
