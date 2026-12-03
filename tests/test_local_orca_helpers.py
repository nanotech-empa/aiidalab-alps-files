"""Install and exercise the native ORCA workers when CI requests the platform test."""

import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
HELPERS = {"local_orca_tools": "orca-tools", "local_orca_dyson": "orca-dyson",
           "local_orca_character": "orca-character"}


def native_plan(arch):
    catalog = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())
    variables = dict(catalog["variables"])
    variables.update(catalog["localhost_platforms"].get(arch, {}).get("variables", {}))
    task = catalog["setup_tasks"]["local_orca_helpers"]
    assert set(task["codes"]) == HELPERS.keys()
    assert len(task["commands"]) == 1
    args = [
        arg.format(**variables, config_files=str(ROOT))
        for arg in task["commands"][0]["arguments"]
    ]
    prefix = Path(args[args.index("--prefix") + 1])
    recipe = Path(args[args.index("--recipe") + 1])
    assert json.loads(recipe.read_text())["architecture"] == arch
    digest = hashlib.sha256(recipe.read_bytes()).hexdigest()
    for key, command in HELPERS.items():
        code = catalog["codes"][key]
        assert Path(code["filepath_executable"].format(**variables)) == prefix / "bin" / command
        receipt = code["runtime_receipt"]
        assert Path(receipt["path"].format(**variables)) == prefix / "empa-runtime.json"
        assert receipt["recipe_sha256"].format(**variables) == digest
    return args, prefix, recipe


def test_both_host_architectures_install_the_same_helper_programs():
    locks = [json.loads(native_plan(arch)[2].read_text()) for arch in ("aarch64", "x86_64")]
    arm, intel = locks
    for field in ("source_commit", "launchers", "source_files", "checks", "executables"):
        assert arm[field] == intel[field]
    assert [(a["name"], a["version"]) for a in arm["artifacts"]] == [
        (a["name"], a["version"]) for a in intel["artifacts"]
    ]


@pytest.mark.skipif(os.getenv("TEST_NATIVE_ORCA_HELPERS") != "1", reason="requires native wheel downloads")
def test_install_run_calcjob_inputs_and_reuse(tmp_path):
    args, expected_prefix, recipe = native_plan(platform.machine())
    prefix = tmp_path / expected_prefix.name
    args[0] = sys.executable
    args[args.index("--prefix") + 1] = str(prefix)
    # The job-input fixture needs its own upstream archive after Setup clears staging.
    import runpy
    lock = json.loads(recipe.read_text())
    src = next(a for a in lock["artifacts"] if a.get("type") == "source-files")
    archive = runpy.run_path(str(ROOT / "scripts/install-local-runtime.py"))["artifact"](src, tmp_path / "test-inputs")
    subprocess.run(args, check=True)
    marker = prefix / "empa-runtime.json"
    installed = marker.read_bytes()
    assert json.loads(installed)["status"] == "INSTALLED_AND_CHECKED"

    # Stage the actual input scripts submitted by the app at the selected revision.
    jobs = {}
    with tarfile.open(archive) as release:
        for command, script in (("orca-tools", "store_electronic.py"), ("orca-dyson", "compute_kondo.py")):
            job = tmp_path / command
            job.mkdir()
            source = f"aiidalab-orca-{lock['source_commit']}/backend/src/aiida_empa_orca/scripts/{script}"
            (job / script).write_bytes(release.extractfile(source).read())
            jobs[command] = job

    storage = jobs["orca-tools"]
    data = b"small electronic storage fixture"
    (storage / "source").mkdir()
    (storage / "source" / "sample.gbw").write_bytes(data)
    (storage / "request.json").write_text(json.dumps({
        "files": ["sample.gbw"], "storage": "repository", "threshold_bytes": 1024,
    }))
    subprocess.run([prefix / "bin/orca-tools", "store_electronic.py"], cwd=storage, check=True)
    manifest = json.loads((storage / "manifest.json").read_text())
    assert manifest["files"][0]["sha256"] == hashlib.sha256(data).hexdigest()

    dyson = jobs["orca-dyson"]
    # Same single-orbital reference case as the app's test_kondo.py.
    transitions = [
        dict(id=side, side=side, final_multiplicity=1, final_charge=charge,
             final_state_uuid=side, final_root=0, energy_ev=energy,
             active_coefficients=[1.0], active_indices=[0], strength=1.0)
        for side, charge, energy in [("removal", 1, -2.0), ("addition", -1, 3.0)]
    ]
    table = dict(initial_state_uuid="initial", orbital_reference_uuid="common",
                 initial_state=dict(multiplicity=2, charge=0), active_space=dict(electrons=1, orbitals=[0]),
                 strength_convention="highest_ms_component", transitions=transitions)
    (dyson / "request.json").write_text(json.dumps({"parameters": {}, "table": table}))
    subprocess.run([prefix / "bin/orca-dyson", "compute_kondo.py"], cwd=dyson, check=True)
    result = json.loads((dyson / "channels.json").read_text())
    assert math.isclose(result["channels"][0]["exchange_over_v2_inv_ev"], 2 / 2 + 2 / 3)

    character = prefix / "bin/orca-character"
    assert json.loads(installed)["code_extras"] == {"aiidalab_orca_role": "orbital_character"}
    assert subprocess.run([character, "other.py"], cwd=tmp_path).returncode != 0
    (tmp_path / "orbital_character.py").write_text(
        "import numpy as np\nprint(np.linalg.eigvalsh([[1., 0.], [0., 1.]]).sum())\n"
    )
    assert subprocess.check_output([character, "orbital_character.py"], cwd=tmp_path, text=True).strip() == "2.0"

    repeated = subprocess.run(args, check=True, capture_output=True, text=True)
    assert '"status": "MATCHING_EXISTING_RUNTIME"' in repeated.stdout
    assert marker.read_bytes() == installed


@pytest.mark.parametrize("arch", ["aarch64", "x86_64"])
def test_orca_selection_includes_both_pdos_codes_and_both_cube_roles(arch):
    catalog = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())
    apps = yaml.safe_load((ROOT / "applications.yml").read_text())["applications"]
    assert {"local_orca_2json", "local_orca_character",
            "local_orca_cube_render"} <= set(apps["orca"]["codes"])
    assert {name for name, app in apps.items() if "local_orca_character" in app["codes"]} == {"orca"}
    assert "local_cubehandler" not in apps["orca"]["codes"]
    render = catalog["codes"]["local_orca_cube_render"]
    assert render["default_calc_job_plugin"] == "empa_orca.cube_render"
    check, = render["runtime_checks"]
    assert check["arguments"] == [render["filepath_executable"], "shrink", "--help"]
    assert check["code_extras"] == {"aiidalab_orca_role": "cubehandler"}
    _, _, recipe = native_plan(arch)
    lock = json.loads(recipe.read_text())
    code = catalog["codes"]["local_orca_character"]
    assert code["default_calc_job_plugin"] == "empa_orca.orbital_character"
    assert code["runtime_receipt"]["extras"] == lock["code_extras"] == {"aiidalab_orca_role": "orbital_character"}
    for key in ("local_orca_tools", "local_orca_dyson"):
        assert "aiidalab_orca_role" not in catalog["codes"][key]["runtime_receipt"]["extras"]
