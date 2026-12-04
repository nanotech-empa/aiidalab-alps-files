# Complete EMPA deployment matrix

Setup selects Codes from the installed GUI applications and property plugins, the
chosen computer and account, and the architecture of the **target**. Localhost
uses the architecture of the Linux container. Choosing a remote computer uses
its own modules or uenvs even when the notebook runs on a different architecture.

| Runtime | Localhost Linux (ARM64 and Intel/AMD x86-64) | Tigu | Daint |
| --- | --- | --- | --- |
| Quantum ESPRESSO | Recognize Codes supplied by the official QE app | Shared module or personal recipe for `pw`, `pp`, `projwfc`, `dos`, `pw2wannier90` | QE 7.5 uenv for the same five plus `hp` |
| CP2K and SPM | Native CP2K 2026.2 OpenMPI (conda-forge build 10), matching basis/potential data and SPM workers | CP2K CPU psmp and SPM modules with matching MPI | CP2K and native SPM uenvs |
| QE-PP PythonJob and Critic2 | Managed Python worker and support runtime | Python worker and support modules | Worker and support uenvs |
| Wannier90 (v4 or newer) | Reuse the QE environment’s working v4 binary and registration when available. Otherwise use the managed 4.0.3 recipe. | Versioned 4.0.3 MPI module | Dedicated 4.0.4 uenv with Cray MPICH |
| BandUPpy, SKEAF, wan2skeaf | Native workers and converter | Modules | Worker, support and conversion uenvs |
| Bader, PPAFM, Phonopy | Native support runtime and separate Phonopy 3.5.1 worker | Modules | Support and Phonopy uenvs |
| CubeHandler and ORCA rendering | Headless graphics runtime | Rendering module | Headless rendering uenv for Surfaces/Nanoribbons |
| ORCA, orca_plot, orca_2json | Verified installation or authorized vendor download and matching OpenMPI | Licensed site module | Excluded |
| ORCA tools and Dyson | Install or reuse verified native helpers | Module | Excluded |
| Block2 and quantum-energy worker | Native recipes | Modules | Model and quantum uenvs |
| Julia/ITensor | Native Julia with frozen engine, Project, Manifest and depot | Modules and frozen engine | Shared Julia/ITensor engine and Slurm drivers |
| PythTB | Native worker from installed app source | Native worker and Slurm integration | Excluded |
| Gaussian | Excluded | Licensed site distribution when its app is installed | Excluded |

On a fresh localhost, the support installers use separate locked environments for
Bader, PPAFM, Wannier90, SKEAF and Critic2. Tigu has one module per tool,
including Phonopy. Adding another app provisions its missing components.
Existing complete support installations can still supply their original Codes.

Surfaces and Nanoribbons both request CP2K and the SPM workers shipped by
cp2k-spm-tools. The renderer and CubeHandler use the same CubeHandler package.
ORCA plotting and JSON export ship in the licensed ORCA archive. Both ORCA
helpers belong to the ORCA app. ITensor's two commands use the same engine and
Julia. QE programs on Tigu come from one QE distribution. Daint pulls the
selected published uenv as a unit; the table below lists its bundled programs.

With ORCA, Surfaces, Nanoribbons, QE, EMPA QE postprocessing, the QE-PP and
vibroscopy plugins, Model and PythTB installed, Setup maps the same 26 Code
keys on either local CPU, 31 on Tigu and 25 on Daint. Three local vendor Codes
require an authorized ORCA source or a verified installation. ORCA tools and
Dyson can be installed independently. The official QE app owns its local QE
Codes separately. Each application selects only its own requirements.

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

ORCA, Gaussian and PythTB are not installed on Daint.

Reuse an existing compatible uenv first. Build missing images with the CSCS
`uenv build` service using `uenv-recipes/daint/` and
`scripts/build-daint-uenv.py`. The service namespace is accessible to all CSCS
users; a group-only filesystem repository is a different supported distribution
route. Only redistribute software cleared for this audience. Keep credentials
and research inputs outside the recipe.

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
| QE7.5 including pw2wannier90.x | `quantumespresso/v7.5:v3` (existing official image) | `default` |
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
The QE Wannier property uses the QE uenv for `pw.x`, `projwfc.x` and
`pw2wannier90.x`. Its Wannier90 Code uses the `default` view of
`empa-wannier90/4.0.4:3147654994` and
`/user-environment/native/wannier90/bin/wannier90.x`. Each calculation mounts
the image attached to its Code. The QE image still contains Wannier90 3.1.0.
The December 3 service build for `daint%gh200` has image ID `2f537b24373b0d8f`.
Its recipe is in `uenv-recipes/daint/empa-wannier90`. Setup checks the selected
Wannier90 executable with `-v` before registration.
On Daint, Setup also supplies the MPI launcher on first use and preserves an
executable launcher already present in the account.

Phonopy continues to reuse
the suitable existing `critic2/1.2:1952527021` image.

### Model Hamiltonians on Daint

The ground-state and spectral-segment Codes share the CSCS service image
`empa-itensor/4f7f2f96:3152375094` and the `default` view. Setup pulls
the image and verifies its launchers and provenance receipt. The image
includes Julia 1.12.6, the locked packages and artifacts, and the upstream
Slurm drivers. Julia can write scratch files in the calculation directory.
Block2 retains its existing image. Existing calculations keep their original
Code references.

To obtain the same image directly on Daint:

```bash
uenv image pull service::empa-itensor/4f7f2f96:3152375094
uenv image inspect empa-itensor/4f7f2f96:3152375094
```

Image SHA-256 is `05611d0e230700d91cc9e89c03518533519a583870c6f19bf1d029f29cd1b60a`.
The native entry points are `/user-environment/native/itensor/bin/itensor-spin-gs`
and `/user-environment/native/itensor/bin/itensor-spin-segment`.
[CSCS build log](https://cicd-ext-mw.cscs.ch/ci//uenv/build?image=dc976pbbrris71umor1g-3690753405420143)
and [upstream engine](https://github.com/nanotech-empa/aiida-itensor-spin/tree/4f7f2f963bacb5e870fc118842004e31609c7c55/remote).

On December 4, 2026, a single-node GH200 Slurm job ran both drivers on
a four-site open spin-1/2 Heisenberg chain with uniform exchange of 1 meV.
The ground-state energy was −1.6160254037844388 meV. The spectral driver
read that checkpoint and collected all 12 site/channel tasks into 200
finite spectrum rows. To repeat the check, run `tests/daint_itensor_smoke.py`
in an empty job directory with this image, the default view, one Slurm task
and two CPUs. Multi-node scaling and submission through the Model
Hamiltonians GUI remain separate checks.
