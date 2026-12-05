#!/usr/bin/env bash
# Run inside the pinned CSCS GNU/Open MPI uenv on Daint GH200.
set -euo pipefail
kit=$(cd -- "$(dirname -- "$0")" && pwd -P)
work=$(realpath -e -- "${1:?Directory created by fetch-sources.py}")
cd "$work"
umask 022
[[ $(uname -m) == aarch64 ]]
py=/user-environment/env/default/bin/python3
"$py" -I -c 'import sys; assert sys.version_info[:2] == (3, 14)'
[[ ! -e group.squashfs && ! -e SHA256SUMS && ! -e built-wheel ]] || { echo "Use a fresh build directory" >&2; exit 1; }
"$py" -I "$kit/fetch-sources.py" --verify "$work"
mkdir image
mkdir -p image/{bin,lib,meta,python,share/licenses/openblas}
unzip -p openblas.conda 'pkg-*.tar.zst' |
    tar --zstd -xOf - lib/libopenblas64_p-r0.3.34.so > image/lib/libopenblas64_p-r0.3.34.so
blas_hash=$("$py" -c 'import json,sys;print(json.load(open(sys.argv[1]))["openblas"]["library_sha256"])' "$kit/sources.json")
printf '%s  %s\n' "$blas_hash" image/lib/libopenblas64_p-r0.3.34.so | sha256sum -c -
ln -s libopenblas64_p-r0.3.34.so image/lib/libopenblas64_.so.0
unzip -p openblas.conda 'info-*.tar.zst' |
    tar --zstd -xf - -C image/share/licenses/openblas --strip-components=2 info/licenses
install -m 755 "$kit/fulqrum" image/bin/fulqrum
install -m 644 "$kit/fulqrum-run.py" image/bin/fulqrum-run.py
cp "$kit/env.json" "$kit/sources.json" image/meta/
# Retain upstream and bundled third-party notices at their original relative paths.
while IFS= read -r -d '' path; do
    case "${path##*/}" in
        LICENSE*|License*|LICENCE*|COPYING*|NOTICE*|COPYRIGHT*)
            install -D -m 644 "src/$path" "image/share/licenses/fulqrum/$path" ;;
    esac
done < <(git -C src ls-files -z --recurse-submodules)
export CUDA_HOME
CUDA_HOME=$(dirname "$(dirname "$(readlink -f /user-environment/env/default/bin/nvcc)")")
export FQ_BLAS_LIB="$work/image/lib/libopenblas64_.so.0"
export LD_LIBRARY_PATH="$work/image/lib:${LD_LIBRARY_PATH:-}"
export FQ_BUILD_GPU=1 FQ_CUDA_ARCH=sm_90 FQ_BUILD_PARALLEL="${BUILD_JOBS:-8}"
export MAKEFLAGS="-j$FQ_BUILD_PARALLEL" CC=gcc CXX=g++ MPICC=mpicc CFLAGS=-g0 CXXFLAGS=-g0
export PYTHONNOUSERSITE=1 PYTHONPATH="$work/wheels/pip-26.3-py3-none-any.whl"
export PIP_CONFIG_FILE=/dev/null PIP_NO_INDEX=1 PIP_FIND_LINKS="$work/wheels"
mkdir built-wheel
"$py" -m pip wheel --no-deps --wheel-dir built-wheel ./src
"$py" -m pip install --target image/python --no-compile --only-binary=:all: \
    built-wheel/fulqrum-*.whl 'cupy-cuda13x==14.2.0' 'mpi4py==4.1.2'
"$py" -I -c 'import importlib.metadata as m,json; print(json.dumps({d.metadata["Name"]:d.version for d in m.distributions(path=["image/python"])},indent=2))' > image/meta/python-packages.json
sha256sum built-wheel/*.whl > image/meta/built-wheel.sha256
mksquashfs image group.squashfs -all-root -noappend -comp zstd -processors "$FQ_BUILD_PARALLEL"
sha256sum group.squashfs > SHA256SUMS
