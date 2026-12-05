#!/usr/bin/env bash
# Run in a fresh allocation with the site's module initialization and two CPU slots.
set -euo pipefail
site=${1:?tigu or hali}
spec=${2:?One exact spec from provider-specs.txt}
receipt=${3:?New receipt directory}
[[ $site == tigu || $site == hali ]]
kit=$(cd -- "$(dirname -- "$0")" && pwd)
grep -Fxq -- "$spec" "$kit/provider-specs.txt"
mkdir -- "$receipt"
python3 "$kit/check-host.py" "$site" > "$receipt/host.json"
sp=("${SPACK_ROOT:?}/bin/spack" -e "${EMPA_ENV:?}")
prefix=$("${sp[@]}" location -i "$spec")
mod=$("${sp[@]}" module tcl find "$spec")
module use "$EMPA_ENV/modulefiles"
module load "$mod"
printf '%s\n' "$mod" > "$receipt/module.txt"
cp "$prefix/.spack/spec.json" "$receipt/spack-spec.json"
name=${spec#empa.}
python3 "$kit/verify-provider.py" "${name%@*}" "$prefix" > "$receipt/result.json"
cat "$receipt/result.json"
