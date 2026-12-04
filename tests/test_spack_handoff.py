"""Contract of the first shared Spack environment and its native host checks."""

import runpy
from pathlib import Path

import pytest
import yaml  # type: ignore[import-untyped]

KIT = Path(__file__).resolve().parents[1] / "spack" / "tigu-hali"
check_host = runpy.run_path(str(KIT / "check-host.py"))["check_host"]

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
