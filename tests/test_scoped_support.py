"""Check the actual download/build lists for both native localhost targets and Tigu."""

import hashlib
import json
import runpy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_support_downloads_and_builds_follow_the_code_plan():
    data = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())
    apps = yaml.safe_load((ROOT / "applications.yml").read_text())["applications"]
    names = {"bader", "ppafm", "wannier90", "skeaf", "critic2", "phonopy"}
    for arch, directory in (("aarch64", "support-aarch64"), ("x86_64", "tigu")):
        for app, expected in (("surfaces", {"bader", "ppafm"}), ("qe_postprocess", {"wannier90", "skeaf"}),
                              ("qe_pp", {"critic2"})):
            for computer in ("mac-localhost", "tigu-modules"):
                selected = set()
                for task in data["setup_tasks"].values():
                    if task["computer"] != computer or not set(apps[app]["codes"]).intersection(task.get("codes", ())):
                        continue
                    args = task["commands"][0].get("arguments", [])
                    if "--family" in args:
                        family = args[args.index("--family") + 1]
                        assert family != "support"
                        if family not in names:
                            continue
                        path = ROOT / "runtime-recipes/tigu" / (family + ".json")
                    elif any("{local_components_dir}" in arg for arg in args):
                        path = ROOT / "runtime-recipes" / directory / Path(args[args.index("--recipe") + 1]).name
                    else:
                        assert not any("{local_support_recipe}" in arg for arg in args)
                        continue
                    recipe = json.loads(path.read_text())
                    artifacts = {a["name"] for a in recipe["artifacts"]}
                    assert artifacts & names == {path.stem}
                    assert all(build["artifact"] == path.stem for build in recipe.get("native_builds", []))
                    assert recipe["architecture"] == (arch if computer == "mac-localhost" else "x86_64")
                    selected.add(path.stem)
                assert selected == expected


def test_tigu_provider_matches_the_staged_sources_and_scoped_module():
    data = yaml.safe_load((ROOT / "runtime-catalog.yml").read_text())
    installer = runpy.run_path(str(ROOT / "scripts/apply-tigu-stack.py"))
    stack = runpy.run_path(str(ROOT / "scripts/deploy-tigu-modules.py"))
    identity, _ = installer["source_bundle"]()
    assert data["variables"]["tigu_stack_source_id"] == identity
    for key in stack["SUPPORT_COMPONENTS"]:
        spec = data["codes"]["tigu_module_" + key]["runtime_provider"]
        recipe = ROOT / "runtime-recipes/tigu" / (key + ".json")
        assert spec["recipe_sha256"] == hashlib.sha256(recipe.read_bytes()).hexdigest()
        prefix, module = stack["FAMILIES"][key]
        assert spec["family"] == key and spec["module"] == module
        assert spec["prefix"] == "{tigu_stack_root}/" + prefix
