#!/usr/bin/env bash
# Run as an ordinary user on an execution node, with the selected QE module loaded.
set -eu -o pipefail
if [[ $# != 5 ]]; then
    echo "Usage: bash verify-qe.sh tigu|hali QE_PREFIX MPI_PREFIX Si.pz-vbc.UPF NEW_RECEIPT_DIR" >&2
    exit 2
fi
site=$1
[[ $site == tigu || $site == hali ]] || exit 2
here=$(cd -- "$(dirname -- "$0")" && pwd)
qe=$(realpath -e -- "$2")
mpi=$(realpath -e -- "$3")
pseudo=$(realpath -e -- "$4")
receipt=$5
# Refuse an existing receipt, including an incomplete run.
mkdir -- "$receipt"
cd -- "$receipt"
python3 "$here/check-host.py" "$site" > host.json
python3 "$here/verify-qe-prefix.py" "$qe" > distribution.tsv
cp "$qe/.spack/spec.json" ./qe-spack-spec.json
printf '%s  %s\n' 6ab22ac0f3309ea597fc4a0c634d11b9c81e1c3a99d9d504eebee2b79a5d699b "$pseudo" | sha256sum -c -
module_list=${LOADEDMODULES:?Load the QE module before running this test}
printf '%s\n' "$module_list" > modules.txt
while IFS=$'\t' read -r program plugin binary; do
    [[ "$plugin" != "-" ]] || continue
    path=$(command -v "$program")
    if [[ "$(realpath -e -- "$path")" != "$binary" ]]; then
        echo "$program resolves to $path in the loaded module; expected $binary" >&2
        exit 1
    fi
    printf '%s\t%s\t%s\n' "$program" "$plugin" "$binary" >> executables.tsv
    ldd "$binary" > "$program.ldd"
    if grep -Fq 'not found' "$program.ldd"; then
        echo "Unresolved shared library in $program.ldd" >&2
        exit 1
    fi
done < distribution.tsv
mpi_lib=$(awk '$1 ~ /^libmpi\.so/ && $2 == "=>" {print $3; exit}' pw.x.ldd)
if [[ -z "$mpi_lib" || "$(realpath -e -- "$mpi_lib")" != "$mpi/"* ]]; then
    echo "pw.x does not resolve libmpi from $mpi" >&2
    exit 1
fi
mpirun="$mpi/bin/mpirun"
[[ "$(realpath -e -- "$(command -v mpirun)")" == "$(realpath -e -- "$mpirun")" ]]
"$mpirun" --version > mpi.txt
# Deliberately use two ranks on one allocated node. Keep only text evidence.
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
cp "$pseudo" "$scratch/Si.UPF"
cp "$here/si.scf.in" "$scratch/"
receipt=$(pwd)
cd -- "$scratch"
export OMP_NUM_THREADS=1
"$mpirun" -np 2 "$qe/bin/pw.x" -in si.scf.in > "$receipt/pw.log" 2>&1
grep -Eq 'Program PWSCF v\.7\.5([[:space:]]|$)' "$receipt/pw.log"
grep -Eq 'Number of MPI processes:[[:space:]]+2|Parallel version \(MPI\), running on[[:space:]]+2 processors' "$receipt/pw.log"
grep -q 'convergence has been achieved' "$receipt/pw.log"
grep -q 'JOB DONE' "$receipt/pw.log"
echo "PASS: QE 7.5 Si SCF, two MPI ranks on $site" | tee "$receipt/result.txt"
