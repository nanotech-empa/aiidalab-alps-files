# Shared scientific software for Tigu and Hali

This is the first Spack environment for Sasha's shared x86-64 software server.
The default installation builds the Quantum ESPRESSO distribution with MPI.
The optional quantum-energy package supplies the ORCA app's CPU Qiskit simulator
and classical energy solvers. Separate packages provide Fulqrum CPU for selected
determinants, Block2 for the ORCA DMRG panel, Julia/ITensor for Model Hamiltonians,
and orbital analysis for ORCA. See [quantum worker installation](#quantum-energy-on-the-shared-server)
and the [provider and validation inventory](../../docs/cluster-providers.md). The QE executables used
by the apps come from one prefix. The build recipe and its dependencies are
selected from the pinned Spack package repository in `spack.yaml`. The
environment uses Spack-generated Tcl modules readable by Lmod.

## Before installation

Sasha chooses a **versioned absolute directory** for the environment, with the
same absolute mount on the build server, Tigu and any participating Hali node.
He sets write access for the installer and read/traverse access for the users.
The environment contains its own `store/` and `modulefiles/`. Please confirm
these paths before registering any AiiDA Code.

Use Linux x86-64-v3 or newer on the build server. Build in a glibc 2.31
userspace with C, C++ and Fortran compilers that support the v3 target, for
example GCC 12. A newer server can host a glibc 2.31 build container with
the shared directory mounted at its final absolute path. Install Git, Python
for Spack, build tools and access to upstream sources on the build server.
Run the host check *inside that build userspace* and separately on both
execution hosts. Native compiler flags or build-cache packages from a newer
system can introduce additional ABI requirements.

## Build server — Sasha

In the reviewed catalog checkout, set `EMPA_ENV` to the agreed **new** version
directory and `SPACK_ROOT` to the intended Spack checkout. Run in Bash:

```bash
set -euo pipefail
: "${EMPA_ENV:?Set the new absolute shared environment directory}"
: "${SPACK_ROOT:?Set the absolute path for the Spack checkout}"
[[ $EMPA_ENV == /* && $SPACK_ROOT == /* ]]
kit="$PWD/spack/tigu-hali"
python3 "$kit/check-host.py" build
if [[ ! -e "$SPACK_ROOT" ]]; then
    git clone --branch v1.2.2 --depth 1 https://github.com/spack/spack.git "$SPACK_ROOT"
fi
test "$(git -C "$SPACK_ROOT" rev-parse HEAD)" = 3e19345b6e12f5ff1b874f4059622fc6a1fd804a
mkdir -- "$EMPA_ENV"
cp "$kit"/{spack.yaml,check-host.py,si.scf.in,verify-qe.sh,verify-qe-prefix.py,qe-7.5-programs.tsv} "$EMPA_ENV/"
cp -R "$kit/spack_repo" "$EMPA_ENV/"
cp "$kit"/{verify-quantum-energy.py,verify-fulqrum.py,verify-block2.py} "$EMPA_ENV/"
cp "$kit"/{verify-itensor.py,verify-orca-character.py} "$EMPA_ENV/"
cp -R "$kit"/{block2-check,itensor-check,provider-check} "$EMPA_ENV/"
cp "$kit"/{provider-specs.txt,verify-provider.py,verify-provider-module.sh} "$EMPA_ENV/"
git rev-parse HEAD > "$EMPA_ENV/catalog-revision.txt"
```

The next block resumes in that directory after an interrupted build. Keep
`spack.lock` with the resulting installation. Use a new version directory for
a new configuration. Run compiler discovery in a dedicated config directory
with the intended build compiler on PATH.

```bash
set -euo pipefail
cd -- "${EMPA_ENV:?}"
export SPACK_USER_CONFIG_PATH="$EMPA_ENV/build-config"
spack_cmd=("$SPACK_ROOT/bin/spack" -e "$EMPA_ENV")
"${spack_cmd[@]}" compiler find --scope=user
"${spack_cmd[@]}" concretize
"${spack_cmd[@]}" spec -Il quantum-espresso
"${spack_cmd[@]}" install --use-buildcache=never
"${spack_cmd[@]}" module tcl refresh --yes-to-all
"${spack_cmd[@]}" find -dl > build-specs.txt
"${spack_cmd[@]}" module tcl find quantum-espresso@7.5 > qe-module.txt
"${spack_cmd[@]}" location -i quantum-espresso@7.5 > qe-prefix.txt
"${spack_cmd[@]}" location -i openmpi@5.0.10 > qe-mpi-prefix.txt
python3 verify-qe-prefix.py "$(cat qe-prefix.txt)" > build-distribution.tsv
curl --fail --location --output Si.pz-vbc.UPF \
  https://raw.githubusercontent.com/wannier-developers/wannier90/3738c0cc953e177a495ea5001ff0f098097712fc/pseudo/Si.pz-vbc.UPF
echo '6ab22ac0f3309ea597fc4a0c634d11b9c81e1c3a99d9d504eebee2b79a5d699b  Si.pz-vbc.UPF' | sha256sum -c -
```

## Acceptance on each execution host

Run as an ordinary user in a **fresh shell on the execution node**, with site
modules initialized and two CPU slots on one node. On Tigu, use a Slurm batch
job or allocation. Set `SITE=tigu` on Tigu. For Hali set `SITE=hali` and
run the same commands on Hali after Sasha confirms its mount and access.
The receipt directory is created in the user's writable job directory. Use a
new name on each attempt and retain the output from failures.

```bash
set -eo pipefail
: "${SITE:?Set tigu or hali on the corresponding machine}"
: "${EMPA_ENV:?Set the mounted absolute environment directory}"
module use "$EMPA_ENV/modulefiles"
module load "$(cat "$EMPA_ENV/qe-module.txt")"
bash "$EMPA_ENV/verify-qe.sh" "$SITE" \
  "$(cat "$EMPA_ENV/qe-prefix.txt")" "$(cat "$EMPA_ENV/qe-mpi-prefix.txt")" \
  "$EMPA_ENV/Si.pz-vbc.UPF" "$PWD/qe-$SITE-$(date +%Y%m%d-%H%M%S)"
```

The build and host checks read the installed Spack spec and verify 103
executable ELF files directly in the QE prefix. A missing file or a symlink
outside that prefix fails the check even if another module supplies the name.
On each execution host the test also checks CPU and libc, module lookup and
library resolution for the 15 AiiDAlab-QE programs, and the MPI launcher and
library used by PW. It runs a two-rank Si SCF and checks version, rank count,
convergence and completion.
Hali needs its own passing receipt to qualify even if it mounts the same files.

### Which executables are covered

The [inventory](qe-7.5-programs.tsv) identifies each binary by its upstream
CMake directory. It covers the QE-owned executable installation targets in the
default CPU build, including PHonon, EPW, HP, NEB, XSpectra and PP. The final
column records the calculation plugin for each of the 15 names in AiiDAlab-QE's
setup. The remaining utilities are available from the same installation.
[QE 7.5 source](https://github.com/QEF/q-e/tree/770a0b2d12928a67048e2f3da8d10d057e52179e)
and [AiiDAlab-QE code list](https://github.com/aiidalab/aiidalab-qe/blob/f811125c5ad405ca46e62bed8cbde92a81567f6a/src/aiidalab_qe/setup/codes.py).

| Consumer | QE executables it uses |
| --- | --- |
| Nanoribbons | pw.x, pp.x, projwfc.x |
| Built-in bands and PDOS | pw.x, projwfc.x, dos.x |
| QE postprocessing property / Bader | pp.x for postprocessing; Bader also uses pw.x |
| QE Wannier functions | pw.x, projwfc.x, pw2wannier90.x |
| EMPA QE postprocessing | pw.x, pp.x, projwfc.x, dos.x, pw2wannier90.x in its catalog selection |
| Vibrational spectroscopy | pw.x; the app also uses its Phonopy worker |
| X-ray absorption | pw.x, xspectra.x (AiiDA entry point `xspec.xspectra`) |

The standalone Wannier90 executable used by the Wannier plugin has its own
version requirement. Phonopy, Bader, Critic2 and the Python workers also have
separate providers. The presence of QE's interface binary `pw2wannier90.x`
does not establish the standalone Wannier90 version.

## Quantum-energy on the shared server

In a new versioned environment prepared above, Sasha can add the worker before
the first concretization. The optional package wraps the pinned Tigu runtime
recipe from catalog v2026.12.0. Spack supplies Python 3.12. The installer
fetches 42 wheels and one ORCA quantum-tools source archive, checks the SHA-256
of each, and installs them in an isolated runtime. Allow HTTPS to the catalog,
GitHub codeload and the Python package file host on the build server. Use a
physical shared directory at its final absolute path. The scheduler and user
accounts only need read and execute access to the installed software.

```bash
cd -- "${EMPA_ENV:?}"
export SPACK_USER_CONFIG_PATH="$EMPA_ENV/build-config"
spack_cmd=("$SPACK_ROOT/bin/spack" -e "$EMPA_ENV")
"${spack_cmd[@]}" add empa.quantum-energy@=2026.12.0
"${spack_cmd[@]}" concretize
"${spack_cmd[@]}" install --use-buildcache=never
"${spack_cmd[@]}" module tcl refresh --yes-to-all
"${spack_cmd[@]}" module tcl find empa.quantum-energy > quantum-module.txt
"${spack_cmd[@]}" location -i empa.quantum-energy > quantum-prefix.txt
```

Sasha runs the following inside a one-CPU compute allocation on Tigu. Repeat
in a separate allocation or normal execution session on Hali after its host
and mount checks. Use a regular account and keep a separate JSON receipt for
each host. Start a fresh module shell with the agreed site initialization.

```bash
cd -- "${EMPA_ENV:?}"
module use "$EMPA_ENV/modulefiles"
module load "$(cat quantum-module.txt)"
prefix=$(cat quantum-prefix.txt)
test "$(readlink -f "$(command -v quantum-energy)")" = "$(readlink -f "$prefix/bin/quantum-energy")"
python3 verify-quantum-energy.py "$prefix" > "quantum-$(hostname -s).json"
```

The check generates four qubits from a synthetic FCIDUMP. In the polarized
sector, all 100 ideal measurements must be `0011` and both solvers must return
−1.25 Ha. In the paired sector it checks 100 counts of `0101`, a sampled
energy of −1.75 Ha and an exact full energy of −1.78851648071345 Ha. It uses the executable under the supplied prefix for every stage.
Return the module, prefix, lockfile and receipts. The AiiDA maintainer then
registers the verified Tigu worker using its real manifest and tests the
ORCA app's worker selector with a normal account. Existing user registrations
and the shared installation have different executable paths.

## Fulqrum CPU on the shared server

Add this optional package for selected-determinant diagonalization. It uses the
Fulqrum 1.0.0rc1 C++/OpenMP Hamiltonian and SciPy ARPACK for the lowest
eigenpairs. It accepts the same `--fcidump`, `--determinants`, `--roots` and
`--tol` arguments as the existing AiiDA shell Code. It writes `result.json`
and `states.npz` in the job directory. The packed uint64 keys store the alpha
bits below the beta bits. Use one process per calculation.

On the build server, use the pinned Spack checkout, C++17/OpenMP v3 compiler and glibc
2.31 environment described above. Allow HTTPS to GitHub (including recursive
submodules) and files.pythonhosted.org. The recipe pins the upstream commit,
installation scripts and ten CPython 3.12 build/runtime wheels by SHA-256.
Build into the final absolute shared mount. Save the lockfile and module name.

```bash
set -euo pipefail
cd -- "${EMPA_ENV:?}"
export SPACK_USER_CONFIG_PATH="$EMPA_ENV/build-config"
spack_cmd=("$SPACK_ROOT/bin/spack" -e "$EMPA_ENV")
"${spack_cmd[@]}" add empa.fulqrum-cpu@=1.0.0rc1
"${spack_cmd[@]}" concretize
"${spack_cmd[@]}" install --use-buildcache=never
"${spack_cmd[@]}" module tcl refresh --yes-to-all
"${spack_cmd[@]}" module tcl find empa.fulqrum-cpu > fulqrum-module.txt
"${spack_cmd[@]}" location -i empa.fulqrum-cpu > fulqrum-prefix.txt
```

From a writable job directory on a Tigu compute node, set `SITE=tigu`.
Use an ordinary account and a fresh module shell. Repeat on Hali with
`SITE=hali` once its mount and permissions are available.

```bash
set -euo pipefail
: "${EMPA_ENV:?}" "${SITE:?}"
python3 "$EMPA_ENV/check-host.py" "$SITE"
module use "$EMPA_ENV/modulefiles"
module load "$(cat "$EMPA_ENV/fulqrum-module.txt")"
prefix=$(cat "$EMPA_ENV/fulqrum-prefix.txt")
test "$(readlink -f "$(command -v fulqrum)")" = "$(readlink -f "$prefix/bin/fulqrum")"
"$prefix/runtime/bin/python" -I "$EMPA_ENV/verify-fulqrum.py" "$prefix" \
  > "fulqrum-$SITE-$(hostname -s).json"
```

The synthetic test diagonalizes a three-orbital, one-electron Hamiltonian.
It compares both energies and eigenvectors with an independent dense solution,
checks the residuals, and exercises the core-energy offset and a shuffled
determinant input. For an authorized comparison with the archived molecular
reference, run the same verification command with
`--fcidump /path/to/FCIDUMP --reference-dir /path/to/reference`. The latter
directory contains `a2-512.npy` and `a2-512-reference-vectors.npz`.
The verifier checks all three file digests and compares both roots to the
independent PySCF/LAPACK result. Only the synthetic inputs are distributed.
Return the module name, resolved prefix, lockfile and per-host JSON receipts.
Once the shared Tigu installation passes the checks, use that exact executable
for the AiiDA Code and verify it with an ordinary user's job.

## Block2 DMRG on the shared server

For the ORCA app’s native DMRG panel, add `empa.block2-dmrg@=0.5.4` to the
same versioned environment before concretizing. The package installs the
official CPU wheel and its locked Tigu dependencies. Its build-time micromamba
is pinned by SHA-256. The module exposes the `block2main` command.

```bash
set -euo pipefail
cd -- "${EMPA_ENV:?}"
export SPACK_USER_CONFIG_PATH="$EMPA_ENV/build-config"
spack_cmd=("$SPACK_ROOT/bin/spack" -e "$EMPA_ENV")
"${spack_cmd[@]}" add empa.block2-dmrg@=0.5.4
"${spack_cmd[@]}" concretize
"${spack_cmd[@]}" install --use-buildcache=never
"${spack_cmd[@]}" module tcl refresh --yes-to-all
"${spack_cmd[@]}" module tcl find empa.block2-dmrg > block2-module.txt
"${spack_cmd[@]}" location -i empa.block2-dmrg > block2-prefix.txt
```

From a writable job directory on each approved execution host, qualify the
module with one CPU and at least 4 GiB of memory. The three-orbital singlet
fixture and generated input are the ORCA app's analytic ground-state example.
[ORCA input at the tested revision](https://github.com/nanotech-empa/aiidalab-orca/blob/6322a4c6605cafa746d03c21bf7b492796999f2d/src/aiidalab_orca/data/dmrg-three-orbital.fcidump).
The test checks the native sweep energies, ground-state expectation of −2 Ha,
density trace 2 and occupations 2, 0, 0. Return the JSON with the module name,
lockfile, resolved prefix and the installed `runtime/empa-runtime.json` receipt.

```bash
set -euo pipefail
: "${EMPA_ENV:?}" "${SITE:?}"
python3 "$EMPA_ENV/check-host.py" "$SITE"
module use "$EMPA_ENV/modulefiles"
module load "$(cat "$EMPA_ENV/block2-module.txt")"
prefix=$(cat "$EMPA_ENV/block2-prefix.txt")
test "$(readlink -f "$(command -v block2main)")" = "$(readlink -f "$prefix/bin/block2main")"
"$prefix/runtime/bin/python" -I "$EMPA_ENV/verify-block2.py" "$prefix" \
  > "block2-$SITE-$(hostname -s).json"
```

## Julia/ITensor and ORCA orbital analysis

Add the package for each capability you intend to deploy. The two ORCA helpers
serve different CalcJobs. `orca-tools` collects compact SCF and optimization
output and `orca-character` computes orbital weights from the native JSON export.
The `orca-helpers` package also provides the existing Dyson dispatcher.

```bash
set -euo pipefail
: "${EMPA_ENV:?}" "${SPACK_ROOT:?}"
cd "$EMPA_ENV"
export SPACK_USER_CONFIG_PATH="$EMPA_ENV/build-config"
sp=("$SPACK_ROOT/bin/spack" -e "$EMPA_ENV")
for spec in empa.itensor-spin@=0.4.3.dev0 empa.orca-character@=2026.12.0 empa.orca-helpers@=2026.12.0; do
    "${sp[@]}" add "$spec"
done
"${sp[@]}" concretize
"${sp[@]}" install --use-buildcache=never
"${sp[@]}" module tcl refresh -y
for name in itensor-spin orca-character orca-helpers; do
    "${sp[@]}" location -i "empa.$name" > "$name-prefix.txt"
    "${sp[@]}" module tcl find "empa.$name" > "$name-module.txt"
done
```

Julia 1.12.6, the upstream spin engine at `4f7f2f96`, its Project and Manifest,
and the installed package depot travel together. Workers use the job directory
for writable Julia caches and run offline. The single-node drivers use the
spin-chain implementation adapted from Gonçalo Catarina, the upstream
SpectralFunction.jl credits and the ITensorMPS licence shipped in the engine.
The four-site open spin-½ antiferromagnet uses three bonds of 1 meV. Its
exact ground energy is −(3 + 2√3)/4 meV. The spectral reference comprises 200
points from Daint job 5529595, keyed by state, site and frequency. Run these
commands from a fresh writable allocation directory on each execution host,
with two CPUs and at least 12 GiB for ITensor.

```bash
set -euo pipefail
: "${EMPA_ENV:?}" "${SITE:?}"
python3 "$EMPA_ENV/check-host.py" "$SITE"
module use "$EMPA_ENV/modulefiles"
module load "$(cat "$EMPA_ENV/itensor-spin-module.txt")"
model=$(cat "$EMPA_ENV/itensor-spin-prefix.txt")
test "$(command -v itensor-spin-gs-local)" = "$model/bin/itensor-spin-gs-local"
test "$(command -v itensor-spin-segment-local)" = "$model/bin/itensor-spin-segment-local"
python3 "$EMPA_ENV/verify-itensor.py" "$model/bin" "$PWD/itensor-job" \
    | tee "itensor-$SITE.log"
```

For ORCA, copy the test worker from the app revision below onto the shared
mount. Sites with restricted outbound access can stage this one Python file on
the build server. The numerical test checks its SHA256 and runs the same worker
the AiiDA CalcJob sends. Its two nonorthogonal basis functions give equal
Löwdin weights on both atoms in both orbitals.

```bash
curl --fail --location --output "$EMPA_ENV/orbital_character.py" \
  https://raw.githubusercontent.com/nanotech-empa/aiidalab-orca/6322a4c6605cafa746d03c21bf7b492796999f2d/backend/src/aiida_empa_orca/scripts/orbital_character.py
```

```bash
set -euo pipefail
: "${EMPA_ENV:?}" "${SITE:?}"
python3 "$EMPA_ENV/check-host.py" "$SITE"
module use "$EMPA_ENV/modulefiles"
module load "$(cat "$EMPA_ENV/orca-helpers-module.txt")"
tools=$(cat "$EMPA_ENV/orca-helpers-prefix.txt")
test "$(readlink -f "$(command -v orca-tools)")" = "$(readlink -f "$tools/bin/orca-tools")"
"$tools/runtime/bin/python" -I -c 'from aiida_orca.parsers.cclib.ccio import ccread'
module load "$(cat "$EMPA_ENV/orca-character-module.txt")"
character=$(cat "$EMPA_ENV/orca-character-prefix.txt")
test "$(readlink -f "$(command -v orca-character)")" = "$(readlink -f "$character/bin/orca-character")"
"$character/runtime/bin/python" -I "$EMPA_ENV/verify-orca-character.py" \
    "$character" "$EMPA_ENV/orbital_character.py" > "orca-character-$SITE.json"
```

Return each host's logs, prefix and module names, lockfile and receipts.
The application needs the `empa_orca.orbital_character` Code with
`aiidalab_orca_role=orbital_character` on the same AiiDA computer as
`orca`, `orca_2json` and the storage Code. Use the site's licensed ORCA/MPI
combination for the full H₂ workflow. The two-basis test uses a synthetic
export and can run before site ORCA is available.

## Tigu site software and AiiDA handover

On Tigu reuse the site's ORCA 6.1.1 at `/store/amsp/ORCA_6_1_1`, its
Open MPI 4.1.1 at `/opt/openmpi-4.1.1`, and Gaussian at `/opt/g16_avx2/g16`.
Use a fresh job environment per code so that QE's MPI and ORCA's MPI stay
separate. If site modules are needed, the [existing administrator
installer](../../docs/tigu-modules-for-administrator.md) has separate
`--families orca` and `--families gaussian` selections. Give these a
Tigu-specific module tree. Before enabling either on Hali, Sasha confirms
licensing, user access, actual installation paths and the matching MPI there.

Sasha returns the approved mounts, the module name and initialization command,
`spack.lock`, `build-specs.txt`, the two prefix files, and each host's receipt.
Using a normal Tigu account, the AiiDA maintainer then checks module load and
the executable paths on Tigu, updates the Tigu entries in the Setup catalog,
and verifies a representative AiiDA job. The catalog's published Tigu
providers stay in use until the new shared provider passes this check.

Nanoribbons already references the same three Tigu Code keys as AiiDAlab-QE.
The existing Tigu provider registers five QE Codes (pw, pp, projwfc, dos and
pw2wannier90). The inventory gives the plugin identifiers for extending that
provider after shared-prefix acceptance. Reuse each Code for all consumers;
preserve older provenance-linked Codes when changing the executable provider.

## Scientific app providers

The twelve roots in [provider-specs.txt](provider-specs.txt) use the catalog's
checksum-pinned Tigu runtime inputs. Each root publishes its own module.
PythonJob and BandUPpy each have an explicitly named Python executable.
Load a single scientific module in a clean job environment. For CP2K use
`cp2k-mpirun` from its module to run `cp2k.psmp` across ranks, and keep the
module's `CP2K_DATA_DIR`. Its MPI is Open MPI 5.0.11. For AiiDA's
`phonopy.phonopy` plugin use `bin/phonopy-aiida`, which passes the plugin's
configuration and structural YAML to Phonopy 4. The module also exports
`phonopy` and `phonopy-init`.

Sasha adds each desired spec on the glibc 2.31 build server after creating
the versioned environment above. Repeat the following block for each line of
the list. Site Python 3.12 used by the virtual environments must be available
at its installed absolute path on both execution hosts. Keep the completed
store, modulefiles and lockfile together.

```bash
cd "${EMPA_ENV:?}"
spec=empa.cp2k-spm@=2026.2
sp=("${SPACK_ROOT:?}/bin/spack" -e "$EMPA_ENV")
"${sp[@]}" add "$spec"
"${sp[@]}" concretize
"${sp[@]}" install --use-buildcache=never "$spec"
"${sp[@]}" module tcl refresh -y
```

On an allocated compute node, choose `SITE=tigu` or `SITE=hali` and a **new**
receipt directory. Run the check in a fresh shell for each provider. It checks
the command selected by the module against the actual Spack prefix, exercises
the app-facing executable and records the concrete spec and numerical result.

```bash
bash "$EMPA_ENV/verify-provider-module.sh" "$SITE" "$spec" "receipt-$SITE-${spec%%@*}"
```

The [acceptance register](../../docs/cluster-providers.md#december-5-compute-node-acceptance)
lists each scientific check and the outstanding site work. Sasha returns one
receipt per supported provider and host plus the approved paths for registering
AiiDA Codes. Run the PythTB cluster check on Tigu only. Its other supported
target is [localhost](../../docs/runtime-installation.md).
