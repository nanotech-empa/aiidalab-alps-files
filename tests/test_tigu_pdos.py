"""The Tigu ORCA selection supplies one dedicated orbital-character worker."""

import hashlib
import json
from pathlib import Path

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]


def test_character_is_an_independent_verified_provider():
    catalog = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())
    apps = yaml.safe_load((ROOT / "applications.yml").read_text())["applications"]
    key = "tigu_module_orca_character"
    assert [app for app, spec in apps.items() if key in spec["codes"]] == ["orca"]
    assert catalog["setup_tasks"]["tigu_modules_character"]["codes"] == [key]
    code = catalog["codes"][key]
    assert code["default_calc_job_plugin"] == "empa_orca.orbital_character"
    provider = code["runtime_provider"]
    recipe = ROOT / "runtime-recipes/tigu/character.json"
    sha = hashlib.sha256(recipe.read_bytes()).hexdigest()
    assert provider["recipe_sha256"] == sha
    assert provider["prefix"].endswith(sha[:10])
    assert code["filepath_executable"] == provider["prefix"] + "/bin/orca-character"
    data = json.loads(recipe.read_text())
    assert (
        provider["extras"]
        == data["code_extras"]
        == {"aiidalab_orca_role": "orbital_character"}
    )
    assert data["executables"] == ["bin/orca-character"]
    assert [wheel["name"] for wheel in data["artifacts"]] == ["numpy"]
    other = ROOT / "runtime-recipes/tigu/helpers.json"
    assert "aiidalab_orca_role" not in json.loads(other.read_text()).get(
        "code_extras", {}
    )


def test_storage_has_the_app_compact_parser_and_a_new_module():
    recipe = ROOT / "runtime-recipes/tigu/helpers.json"
    storage = json.loads(recipe.read_text())
    native = json.loads(
        (ROOT / "runtime-recipes/orca-helpers-linux-x86_64.json").read_text()
    )
    assert storage["source_files"] == native["source_files"]
    assert storage["artifacts"] == native["artifacts"]
    assert {"periodictable", "orca-compact-parser"} <= {
        item["name"] for item in storage["artifacts"]
    }
    assert set(storage["executables"]) == {"bin/orca-tools", "bin/orca-dyson"}
    digest = hashlib.sha256(recipe.read_bytes()).hexdigest()
    codes = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())["codes"]
    for key in ("tigu_module_orca_tools", "tigu_module_orca_dyson"):
        provider = codes[key]["runtime_provider"]
        assert provider["recipe_sha256"] == digest
        assert provider["module"].endswith(digest[:10])
