#!/usr/bin/env bash
# Invoked by Spack with its native compiler wrappers and the staged upstream tree.
set -euo pipefail
kit=$(cd "$(dirname "$0")" && pwd -P)
prefix=${1:?absolute installation prefix}
source_dir=${2:?staged Fulqrum source with its submodules}
python=${3:?absolute CPython 3.12 executable}
jobs=${4:?build concurrency}
[[ $prefix == /* && $source_dir == /* && $python == /* && $jobs =~ ^[1-9][0-9]*$ ]]
[[ $(uname -s -m) == 'Linux x86_64' ]]
"$python" -I -c 'import sys; assert sys.version_info[:2] == (3, 12)'
test ! -e "$prefix/runtime"
mkdir -p "$prefix/bin" "$prefix/libexec"
"$python" -I -m venv "$prefix/runtime"
py="$prefix/runtime/bin/python"
unset PYTHONHOME PYTHONPATH FQ_ARCH
export PYTHONNOUSERSITE=1 FQ_BUILD_GPU=0 FQ_ENABLE_PRIMME_MPI=0 FQ_TBB=0 FQ_BUILD_PARALLEL="$jobs"
export CFLAGS="${CFLAGS:-} -g0 -march=x86-64-v3 -mtune=generic"
export CXXFLAGS="${CXXFLAGS:-} -g0 -march=x86-64-v3 -mtune=generic"
"$py" -I -m pip --isolated install --no-deps --require-hashes --only-binary=:all: -r "$kit/wheels.txt"
"$py" -I -m pip --isolated install --no-cache-dir --no-deps --no-index --no-build-isolation "$source_dir"
"$py" -I -m pip check
install -m 644 "$kit/driver.py" "$prefix/libexec/fulqrum-cpu.py"
install -m 755 "$kit/fulqrum" "$prefix/bin/fulqrum"
