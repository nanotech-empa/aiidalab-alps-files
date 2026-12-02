# Complete EMPA deployment matrix

Setup selects Codes from the installed GUI applications and property plugins, the
chosen computer and account, and the architecture of the **target**. Localhost
uses the architecture of the Linux container. Choosing a remote computer uses
its own modules or uenvs even when the notebook runs on a different architecture.

| Runtime | Localhost Linux ARM64 | Localhost Linux x86-64 | Tigu | Daint |
| --- | --- | --- | --- | --- |
| Quantum ESPRESSO | Recognize Codes provided by the official QE app | Same external provider | Shared module or personal recipe for `pw`, `pp`, `projwfc`, `dos`, `pw2wannier90` | QE 7.5 uenv for the same five plus `hp` |
| CP2K and its data | Native recipe | Deferred | CP2K 2026.2 CPU-only psmp | CP2K 2026.2 uenv |
| SPM (STM, overlap, sparse overlap, CP2K unfolding) | Native recipe | Deferred | Module with matching MPI | Native SPM uenv |
| QE-PP PythonJob and Critic2 | Native recipes or matching Codes | Existing compatible provider Codes can be recognized. Managed recipes deferred | Python worker and support modules | Worker and support uenvs |
| BandUPpy, Wannier90, SKEAF, wan2skeaf | Native recipes for the first three. Check the installed wan2skeaf entry point | Deferred | Modules | Worker, QE, support and conversion uenvs |
| Bader, PPAFM, Phonopy | Native recipes for Bader and PPAFM. Check the installed Phonopy entry point | Deferred | Modules | Support and Phonopy uenvs |
| CubeHandler and ORCA rendering | Native graphics runtime | Deferred | Rendering module | Headless rendering uenv for Surfaces/Nanoribbons |
| ORCA, orca_plot, orca_2json | Licensed download and matching OpenMPI | Licensed generic x86-64 download and matching OpenMPI | Existing licensed site distribution through a module | Excluded |
| ORCA tools and Dyson | Install or reuse verified native helpers | Install or reuse verified native helpers | Module | Excluded |
| Block2 and quantum-energy worker | Native recipes | Deferred | Modules | Model and quantum uenvs |
| Julia/ITensor (ground state and segment) | Frozen engine, Project, Manifest and depot | Deferred | Native modules and frozen engine | Shared Julia and account-authorized private engine |
| PythTB | Native worker | Deferred | Native worker and Slurm integration | Excluded |
| Gaussian | Excluded | Excluded | Licensed site distribution when its app is installed | Excluded |

“Deferred” identifies a missing native Setup recipe. “Check the installed entry
point” means that the catalog can verify and register a program supplied by
another package. A clean-machine installation still needs that provider.
Licences, matching AiiDA plugins and runtime checks apply to each route. A
selection becomes scientifically qualified after a real application calculation.

With ORCA, Surfaces, Nanoribbons, QE, EMPA QE postprocessing, the QE-PP and
vibroscopy plugins, Model and PythTB installed, the catalog maps 26 local,
31 Tigu and 25 Daint Code keys. Five of the 26 local keys have an x86-64 recipe.
An authorized ORCA source or a verified installation enables the three vendor
executables. The other two are the ORCA tools and Dyson helpers. The official
QE app's local Codes are counted separately as an external provider.

PythTB being a Python library does not limit execution to the notebook host.
Installing its package on Tigu alone does not implement submission, result
retrieval or reopening in the app. Keep that connected app change explicit.
The merged integration is
[nanotech-empa/aiidalab-tb#8](https://github.com/nanotech-empa/aiidalab-tb/pull/8).
Models, orbitals and Wannier run through the same native driver on Localhost
and Tigu. Both Codes require PythTB 2.0.2, matching model/postprocessing hashes
and all three capabilities. The prior exact-source GUI/native campaign covered
both targets; a new instance must still qualify its own installation and jobs.

The native quantum task selects the current public `quantum-energy/v1` source,
not the retained older research worker. It installs the SDK without credentials
or hardware-provider calls. Installation/Code-manifest verification and actual
simulator/application qualification must be recorded separately.

## PythonJob is a real consumer requirement

Do not globally remove `aiida-pythonjob` or its Codes. The official
`aiidalab/aiidalab-qe-pp` property plugin imports/submits PythonJob to reduce cube
files; its current builder also requires the Python Code. The remote interpreter
must provide compatible cloudpickle, NumPy/SciPy, `pymatgen.io.common.VolumetricData`
and `skimage.transform`/`skimage.metrics`, not only exist on PATH. Validate them
before registration. `aiida-phonopy` also declares PythonJob as a package
dependency; its ASE workflow uses it, while the normal QE Raman path uses native
QE/Phonopy calculations. Do not confuse those two requirements.

The native EMPA BandUPpy CalcJob does not use PythonJob. Its Code registration is
separate even when both workers use Python. Reuse an existing matching Code
(including an existing `python3@localhost`) rather than silently duplicating or
repointing it. Preserve all historical Codes and provenance.

## Daint shared uenv policy

Reuse an existing compatible uenv first. Build missing images with the CSCS
`uenv build` service using `uenv-recipes/daint/` and
`scripts/build-daint-uenv.py`. The service namespace is accessible to all CSCS
users; a group-only filesystem repository is a different supported distribution
route. Never include private repositories, licensed binaries, credentials or
research data in a public service build. In particular the Model engine's
private source is not a public uenv payload.

Record exact source hash, returned service URL/tag, image identity, view,
executable/data paths, import/MPI tests and the real qualification outcome. A
submitted build is not a completed image. Keep old images and historical
scientific fingerprints; do not overwrite their tags or repoint old Codes.

Installation, registration, a real tiny application calculation, and GUI
results/export/reopening are separate checks for every supported route.

## Built Daint images

The following immutable service builds completed on November17,2026. Image
builds execute the maintained recipe's native import/version checks; this does
not claim Slurm scientific or app GUI acceptance.

| Contents | Runtime label | Selected view |
| --- | --- | --- |
| QE7.5 and bundled Wannier90 3.1.0 | `quantumespresso/v7.5:v3` (existing official image) | `default` |
| CP2K2026.2 | `cp2k/2026.2:v1` (existing official image) | `cp2k` |
| SPM1.6.0/a0e486a, Python3.12, native Cray MPI | `empa-spm-native/1.6.0-a0e486a:3077571942` | `default` |
| PythonJob worker and BandUPpy1.0 | `empa-postprocess/2026.11:3075642218` | `default` |
| CubeHandler0.2.1/245db38 and headless EGL | `empa-render/0.2.1-245db38:3075642343` | `default` |
| Block2 0.5.4 and Julia1.12.6 | `empa-model-native/2026.11:3075642581` | `default` |
| Modern quantum SDK/4d92f718 | `empa-quantum/4d92f718:3075816173` | `default` |
| Bader, SKEAF, Critic2, PPAFM | `empa-support/2026.11-native:3077565151` | `default` |
| Official wan2skeaf0.2.1 converter | `empa-conversion/0.2.1:3077666140` | `default` |

Use `service::` only for registry download/lookup, for example
`uenv image pull service::empa-model-native/2026.11:3075642581`.
Run/inspect/Slurm labels omit that registry prefix, as in the table. The setup
app makes this distinction and verifies the selected view and programs.
Keep Daint Wannier90 bound to the QE image's matching vendor MPI, rather than
the separate support image's Conda OpenMPI build. Phonopy continues to reuse
the suitable existing `critic2/1.2:1952527021` image.

The Model native image contains only public Julia/Block2. Its selected private
engine, unchanged Project/Manifest and private depot are prepared by the scoped
Model task in an account-owned prefix, never embedded in the public image.
That per-user Daint preparation and actual Model GUI/Slurm jobs remain separate
acceptance items. ORCA, Gaussian and PythTB are not installed on Daint.
