"""Retry a failed localhost Conda extraction without replacing installed software."""

import argparse
import fcntl
import json
import os
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path

native = runpy.run_path(str(Path(__file__).with_name("install-local-runtime.py")))


def interrupted_conda_extraction(record, log, prefix, identity):
    """Recognize only our failed offline create before any package was linked."""
    if (
        record.is_symlink()
        or log.is_symlink()
        or not record.is_file()
        or not log.is_file()
    ):
        return False
    try:
        previous = json.loads(record.read_text())
    except (OSError, ValueError):
        return False
    if not isinstance(previous, dict) or any(
        previous.get(k) != v
        for k, v in {
            "status": "FAILED",
            "prefix": str(prefix),
            "recipe_sha256": identity,
        }.items()
    ):
        return False
    error = previous.get("error", "")
    if not isinstance(error, str) or not all(
        k in error for k in ("CalledProcessError", "'create'", "'--offline'")
    ):
        return False
    if prefix.exists():
        if not prefix.is_dir() or any(p.name != "conda-meta" for p in prefix.iterdir()):
            return False
        meta = prefix / "conda-meta"
        if meta.is_symlink() or (
            meta.exists()
            and (
                not meta.is_dir()
                or any(
                    p.name != "history"
                    or p.is_symlink()
                    or not p.is_file()
                    or p.stat().st_size
                    for p in meta.iterdir()
                )
            )
        ):
            return False
    with log.open("rb") as stream:
        stream.seek(max(0, stream.seek(0, os.SEEK_END) - 16384))
        detail = stream.read().lower()
    return any(
        message in detail
        for message in (
            b"libmamba write failed",
            b"libmamba error when extracting package",
            b"no space left on device",
            b"disk quota exceeded",
        )
    )


def install(recipe, prefix, execute=False):
    prefix = native["guarded_path"](prefix)
    if not execute:
        return prepare(recipe, prefix, False)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(
        prefix.parent / f".{prefix.name}-installation.lock",
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600,
    )
    with os.fdopen(fd, "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(
                f"Another installer is already working on {prefix}."
            ) from None
        return prepare(recipe, prefix, True)


def prepare(recipe, prefix, execute):
    record = prefix.parent / f".{prefix.name}-installation.json"
    log = prefix.parent / f".{prefix.name}-installation.log"
    previous_cache = None
    if interrupted_conda_extraction(record, log, prefix, native["checksum"](recipe)):
        if not execute:
            return {"status": "PLAN_ONLY", "prefix": str(prefix)}
        # Rename on the same filesystem. Preserve the failed evidence and leave
        # the content-addressed download cache available to the fresh transaction.
        private_cache = native["guarded_path"](
            native["isolated_environment"](prefix)["CONDA_PKGS_DIRS"]
        )
        previous = Path(
            tempfile.mkdtemp(prefix=f".{prefix.name}-failed-", dir=prefix.parent)
        )
        for path in (
            prefix,
            private_cache,
            record.with_suffix(".explicit.txt"),
            log,
            record,
        ):
            if path.exists() or path.is_symlink():
                name = "package-cache" if path == private_cache else path.name
                path.rename(previous / name)
        previous_cache = previous / "package-cache"
        print(f"Previous attempt diagnostics retained at {previous}", flush=True)
    result = native["install"](recipe, prefix, execute)
    if previous_cache is not None and previous_cache.is_dir():
        # This was the per-prefix cache of the failed, unlinked transaction.
        shutil.rmtree(previous_cache)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--prefix", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        result = install(args.recipe, args.prefix, args.execute)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Runtime installation: {error}\n")
    native["print_summary"](
        result, args.prefix / "empa-runtime.json" if args.execute else None
    )
