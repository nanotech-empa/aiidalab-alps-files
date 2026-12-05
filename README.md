# aiidalab-alps-files
Files needed to set up codes for AiiDAlab on ALPS

For a new cluster installation, start with the [Tigu Spack and Daint uenv recipe index](docs/cluster-recipes.md).

## Daint and Eiger scratch directories

Daint and Eiger computer definitions use
`/ritom/scratch/cscs/{username}/aiida/`. Computer and code labels are unchanged.
The production and development setup apps read these shared definitions; after
updating this repository, inspect and apply the computer updates in the setup app
when no affected workflows are active.

This configuration change does not move existing calculation folders, checkpoints
or uenv images, and does not rewrite existing AiiDA `RemoteData` paths. Relocated
calculations need a separately verified continuation from their new location.

## CP2K band unfolding on Daint

The `cp2kunfolding` code runs the `nanotech_empa.cp2k_unfolding` CalcJob with
the `cp2k-spm-tools` MPI unfolding CLI.

The current `cp2k-spm-tools/1.5.0` uenv provides the Python and MPI runtime but
does not contain that CLI. The retained production definition therefore checks out the exact tested
[nanotech-empa/cp2k-spm-tools#24](https://github.com/nanotech-empa/cp2k-spm-tools/pull/24) commit
under `/users/<cscsuser>/src/cp2k-spm-tools`, and the wrapper prepends that
source tree to `PYTHONPATH`. Replace this temporary source override with the
first released version containing the CLI before making the code production.

## Surfaces v2 preview codes

Four optional STM, overlap, sparse-overlap and unfolding codes use
`cp2k-spm-tools` commit `a0e486a12ad0102c6af5f9a9572c2449ec26e81e` from
[nanotech-empa/cp2k-spm-tools#42](https://github.com/nanotech-empa/cp2k-spm-tools/pull/42),
matching the Surfaces preview's local source. Code labels and wrapper names
contain `surfaces-v2-a0e486a`. The remote source directory includes the complete
commit hash, and setup refuses to retarget or reuse a modified checkout. Earlier
preview executables and production `1.5.0` definitions retain their own paths.
Sparse-overlap conversion remains serial (`withmpi=False`).

The wrappers reuse the existing `cp2k-spm-tools/1.5.0:1658742098` uenv and
`default` view. Its Python is 3.11.9, as verified on Daint on 2026-10-13; this
is separate from the application's Python >=3.12 target. The source override is
experimental and requires runtime validation and review before deployment.
Replace it with a released uenv containing the reviewed CLI before production.

## Bader analysis on Daint

The setup installs `bader-{bader_version}` for the `nanotech_empa.bader`
CalcJob plugin. The source in `bader_src/` is compiled remotely by
`scripts/install_bader.sh` with `gfortran` or `ftn`.

The vendored source is grid-based Bader analysis version 1.05 (2023-08-19),
copyright Wenjie Tang, Andri Arnaldsson, Wenrui Chai, Samuel T. Chill, and
Graeme Henkelman, under GPL-3.0-or-later. It originates from
https://theory.cm.utexas.edu/henkelman/code/bader/.

## Software attribution and scientific acknowledgements

Please credit [aiidalab-alps-files](https://github.com/nanotech-empa/aiidalab-alps-files) and its
[contributors](https://github.com/nanotech-empa/aiidalab-alps-files/graphs/contributors),
and identify the release or immutable commit used. Existing author,
contributor and funding acknowledgements remain authoritative.

Preserve the copyright and permission notices in [LICENSE](LICENSE)
when copying or distributing copies or substantial portions of MIT-licensed
code. Separately licensed components retain their own notices. A name or
repository link does not replace the applicable licence notices.

For research carried out using this environment or the resulting workflows,
acknowledge [AiiDA](https://github.com/nanotech-empa/.github/blob/main/CITATION_GUIDANCE.md#aiida) and [AiiDAlab](https://github.com/nanotech-empa/.github/blob/main/CITATION_GUIDANCE.md#aiidalab)
when each platform was actually used, following their respective citation
guidance. Cite the scientific software and methods actually used as well.

Credit the setup configuration and wrapper scripts separately from installed scientific programs. The MIT notice for repository-authored code does not replace the separate notices for the vendored Bader source and its third-party numerical routines; see [bader_src/README.md](bader_src/README.md). Cite the scientific codes and methods actually used in the resulting calculations.

The [shared credit guide](https://github.com/nanotech-empa/.github/blob/main/CITATION_GUIDANCE.md) keeps software attribution, licence
compliance and scientific citation requests separate. Scientific citation
requests are not additional MIT licence conditions.


## Selective setup and personal Docker catalog

The schema-5 configuration requires the matching current setup app. Use both
repositories' merged `main` branches and record the resolved commits for a new
instance. `runtime-catalog.yml` adds personal Linux-container Codes and scoped
Tigu/Daint definitions. Source integration and fresh-instance qualification are
recorded separately. PythTB models, orbitals and Wannier use the native
`empa_tb.calculate` Code on Localhost or Tigu.

The localhost candidate now includes versioned native installation recipes,
standard Block2 metadata, frozen Julia/Model preparation and a shared headless
renderer. Selected source candidates remain distinct from published releases.

Installation tasks are scoped to the selected computer/code subset. The setup
no longer replaces a user's remote `.bashrc`, and selected Eiger CP2K setup
installs its own data files. Quantum-worker updates are deferred.

Read [runtime installation and the deployment matrix](docs/runtime-installation.md)
for what the app installs, native/licensed prerequisites, and the SSH/Ritom
failure handling. A catalog entry does not establish a qualified deployment.

For Tigu shared modules, see the [administrator handoff and provider policy](docs/tigu-modules-for-administrator.md). Site module deployment and Tigu qualification are distinct from the ARM64 localhost test.
