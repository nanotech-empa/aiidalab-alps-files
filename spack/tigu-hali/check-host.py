#!/usr/bin/env python3
"""Check the native build host or an execution node, using the system Python."""

import argparse
import json
import os
import platform
from pathlib import Path

# Linux exposes AVX only when usable by the OS. pni and abm are Linux aliases.
V3 = set(
    "lm cmov cx8 fpu fxsr mmx sse sse2 cx16 lahf_lm popcnt ssse3 sse4_1 sse4_2 "
    "avx avx2 bmi1 bmi2 f16c fma movbe xsave".split()
)


class IncompatibleHost(ValueError):
    """Explain which deployment role and host requirement failed."""

    def __init__(self, role, reason):
        super().__init__(f"{role}: {reason}")


def check_host(role, system, machine, libc, cpuinfo):
    if (system, machine) != ("Linux", "x86_64"):
        raise IncompatibleHost(role, f"requires x86_64 Linux, found {system} {machine}")
    name, version = libc.split()
    parts = tuple(map(int, version.split(".")[:2]))
    if name != "glibc" or parts < (2, 31) or (role == "build" and parts != (2, 31)):
        required = "glibc 2.31" if role == "build" else "glibc >=2.31"
        raise IncompatibleHost(role, f"found {libc}, need {required}")
    flag_sets = [
        line.split(":", 1)[1].split()
        for line in cpuinfo.splitlines()
        if line.partition(":")[0].strip() == "flags"
    ]
    if not flag_sets:
        raise IncompatibleHost(role, "Missing x86 feature flags in /proc/cpuinfo")
    available = set.intersection(*(set(flags) for flags in flag_sets))
    missing = sorted(V3 - available)
    for aliases in ({"pni", "sse3"}, {"abm", "lzcnt"}):
        if available.isdisjoint(aliases):
            missing.append("/".join(sorted(aliases)))
    if missing:
        raise IncompatibleHost(
            role, "Missing x86-64-v3 features: " + ", ".join(missing)
        )
    return {
        "site": role,
        "host": platform.node(),
        "machine": machine,
        "libc": libc,
        "target": "x86_64_v3",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["build", "tigu", "hali"])
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                check_host(
                    args.role,
                    platform.system(),
                    platform.machine(),
                    os.confstr("CS_GNU_LIBC_VERSION"),
                    Path("/proc/cpuinfo").read_text(),
                )
            )
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
