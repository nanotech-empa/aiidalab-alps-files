# ORCA and Gaussian on Tigu

After preparing the 19 shared build specs, use this recipe on Tigu to install
the site's existing ORCA 6.1.1 and Gaussian 16 trees in a stable layout.
A separate Spack environment records these two external packages and produces
their Tcl modules. ORCA retains its site Open MPI 4.1.1 at `/opt/openmpi-4.1.1`.

## Install on the site filesystem

Sasha chooses a physical directory `TIGU_SITE` visible at the same absolute
path on Tigu's compute nodes. Provision `$TIGU_SITE/orca` and
`$TIGU_SITE/gaussian` first with the access rules for each licensed program,
including any restrictions currently imposed by parent directories or mounts.
Use a Tigu-only mount or export for these files. The public Git repository and
the shared Tigu/Hali Spack store contain only recipes for these programs.

Run on a Tigu Linux host with access to the original installations, the shared
Spack checkout, Python 3.8+ and rsync. Run the staging command as a site
administrator able to preserve file ownership, groups, modes, ACLs and xattrs.
Set `EMPA_ENV` and `SPACK_ROOT` as in the shared installation guide.

```bash
set -euo pipefail
: "${TIGU_SITE:?Set the site software directory}" "${EMPA_ENV:?}" "${SPACK_ROOT:?}"
python3 "$EMPA_ENV/tigu-site/prepare-site.py" \
    --site-root "$TIGU_SITE" --empa-repo "$EMPA_ENV/spack_repo/empa"
sp=("$SPACK_ROOT/bin/spack" -e "$TIGU_SITE/spack-env")
"${sp[@]}" concretize
"${sp[@]}" install
"${sp[@]}" module tcl refresh -y
"${sp[@]}" find -p
```

| Module | Source on Tigu | Executable for AiiDA |
| --- | --- | --- |
| `empa/tigu-orca/6.1.1` | `/store/amsp/ORCA_6_1_1` | `$TIGU_SITE/orca/6.1.1/orca` (also `orca_plot` and `orca_2json` in the same directory) |
| `empa/tigu-gaussian/16` | `/opt/g16_avx2` | `$TIGU_SITE/gaussian/16/g16/g16` |

The installer copies the complete trees, checks their contents against the
sources and reuses matching installations. If an existing target differs it
reports the difference. A site can instead install from its licensed media
directly into these directories and pass the final program directories as
`--orca-source` and `--gaussian-source`. Set `--orca-mpi` if the matching
site MPI lives elsewhere. Keep the resulting manifest and lockfile on Tigu.

## Verify as an ordinary Tigu user

Use a fresh module shell for each program on a Tigu compute node. Supply two
CPU slots for ORCA and use a writable job directory for inputs and scratch.

```bash
set -euo pipefail
module use "${TIGU_SITE:?}/spack-env/modulefiles"
(
    module load empa/tigu-orca/6.1.1
    cd "$(mktemp -d "$PWD/orca-test.XXXXXX")"
    for exe in orca orca_plot orca_2json; do
        test "$(command -v "$exe")" = "$TIGU_SITE/orca/6.1.1/$exe"
    done
    mpirun --version | grep -E 'Open (MPI|RTE)\)? 4\.1\.1([[:space:]]|$)'
    printf '%s\n' '! HF STO-3G PAL2' '* xyz 0 1' 'H 0 0 0' 'H 0 0 0.74' '*' > h2.inp
    "$TIGU_SITE/orca/6.1.1/orca" h2.inp > h2.out
    grep -E 'Program Version +6\.1\.1([[:space:]]|$)' h2.out
    grep 'ORCA TERMINATED NORMALLY' h2.out
)
(
    module load empa/tigu-gaussian/16
    cd "$(mktemp -d "$PWD/g16-test.XXXXXX")"
    test "$(command -v g16)" = "$TIGU_SITE/gaussian/16/g16/g16"
    export GAUSS_SCRDIR="$PWD"
    printf '%s\n' '#p HF/STO-3G' '' 'H2 site check' '' '0 1' 'H 0 0 0' 'H 0 0 0.74' '' > h2.com
    g16 < h2.com > h2.log
    grep 'Normal termination of Gaussian 16' h2.log
)
```

Return the absolute executable paths, module initialization command, module
names and both job logs to the AiiDA maintainers. Keep the previous installations
available to jobs and AiiDA Codes that still reference them.
