# Quantum ESPRESSO 7.5 on Tigu and Hali

This is the first Spack environment for Sasha's shared x86-64 software server.
It builds the Quantum ESPRESSO distribution with MPI. Its six executables used
by AiiDAlab come from one prefix. The build recipe and its dependencies are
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
cp "$kit"/{spack.yaml,check-host.py,si.scf.in,verify-qe.sh} "$EMPA_ENV/"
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

The test checks CPU and libc, module resolution for six executables, dynamic
libraries, and agreement between the MPI launcher and the MPI used by PW.
It then runs a two-rank Si SCF and checks its version, rank count, convergence
and completion. The other five executables receive path and linkage checks.
Hali needs its own passing receipt to qualify even if it mounts the same files.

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

During that registration, verify Nanoribbons on Tigu by selecting it alone:
its QE requirements are `pw.x`, `pp.x` and `projwfc.x`. The current Tigu
catalog lists the corresponding Code keys under QE and omits them from
Nanoribbons. Reuse the three keys once the shared paths have been verified.

Further Spack recipes are qualified one family at a time. The existing
[versioned Tigu runtime recipes](../../runtime-recipes/tigu/) and
[administrator instructions](../../docs/tigu-modules-for-administrator.md)
record the inputs for CP2K and the SPM tools, the Julia/Model Hamiltonians
backend, and the remaining workers. Their existing qualification is specific
to those builds and does not qualify a future Spack build or Hali.
