# Installing the AiiDAlab codes on Tigu and Daint

Choose the provider in the column for the computer that will run the calculation. Several apps can use the same installation. In particular, AiiDAlab-QE, Nanoribbons and the QE properties share one Quantum ESPRESSO distribution on each machine. Applications and plugins declare their Code requirements in [applications.yml](../applications.yml). The [acceptance record](cluster-providers.md) describes which installations have actually run on a compute node.

| Software used by the apps | Tigu installation | Daint installation (GH200) |
| --- | --- | --- |
| Quantum ESPRESSO 7.5 | Upstream `quantum-espresso` with MPI. The [distribution manifest](../spack/tigu-hali/qe-7.5-programs.tsv) lists 103 programs and identifies the 15 AiiDAlab-QE entry points. | CSCS `quantumespresso/v7.5:v3`, default view. Nanoribbons uses the same `pw.x`, `pp.x`, and `projwfc.x` as QE. [Nanoribbons catalog change](https://github.com/nanotech-empa/aiidalab-alps-files/pull/19) |
| CP2K and SPM tools for Surfaces and Nanoribbons | `cp2k-spm` supplies CP2K, data and MPI, plus STM, overlap, sparse overlap and unfolding. | CSCS `cp2k/2026.2:v1`, view `cp2k`. The four SPM tools use [empa-spm-native](../uenv-recipes/daint/empa-spm-native), tag `1.6.0-a0e486a:3077571942`. |
| Wannier90 and conversion to SKEAF | `wannier90-empa` 4.0.3 and `wan2skeaf` 0.2.1. The QE interface `pw2wannier90.x` comes from QE. | [empa-wannier90](../uenv-recipes/daint/empa-wannier90) `4.0.4:3147654994` and [empa-conversion](../uenv-recipes/daint/empa-conversion) `0.2.1:3077666140`. |
| Band unfolding and QE-PP PythonJob | `banduppy-worker` and `qe-pp-python`, each with its own Python executable. | [empa-postprocess](../uenv-recipes/daint/empa-postprocess) `2026.11:3075642218` contains both environments. |
| Bader, Critic2, SKEAF and probe-particle AFM | `bader-empa`, `critic2-empa`, `skeaf-empa` and `ppafm-empa`. | [empa-support](../uenv-recipes/daint/empa-support) `2026.11-native:3077565151`. |
| Phonopy (vibrational spectroscopy) | `phonopy-empa` includes the AiiDA adapter `phonopy-aiida`. | Use Phonopy 2.25.0 from the existing `critic2/1.2:1952527021` image, default view. [Recovered Phonopy build recipe](../uenv-recipes/daint/critic2-phonopy). Critic2 itself uses the support image above. |
| CubeHandler (headless rendering) | `cubehandler-empa`. | [empa-render](../uenv-recipes/daint/empa-render) `0.2.1-245db38:3075642343`. |
| QPU simulation and classical energy solvers | `quantum-energy` provides Qiskit Statevector for CPU sampling, PySCF FCI and selected CI. | [empa-quantum](../uenv-recipes/daint/empa-quantum) `4d92f718:3075816173`, with the same worker operations. |
| Fulqrum selected-determinant diagonalization | `fulqrum-cpu` 1.0.0rc1. | Fulqrum GPU uses the GNU/Open MPI base plus a second image mounted at `/user-tools`. See the [GPU recipe and distribution instructions](../uenv-recipes/daint/fulqrum-gpu). The [source build](../uenv-recipes/daint/fulqrum-gpu/build-source.sh) uses the pinned CUDA/PRIMME sources. The handover identifies the qualified image and its distribution status. |
| Block2 DMRG | `block2-dmrg` 0.5.4. | [empa-model-native](../uenv-recipes/daint/empa-model-native) `2026.11:3075642581` supplies `block2main`. |
| Model Hamiltonians ground states and spectra | `itensor-spin` includes Julia 1.12.6 and the pinned ITensor engine for both drivers. Small NumPy exact-diagonalization cases run inside the app. | `empa-itensor/4f7f2f96:3152375094`, default view. The [shared image recipe](https://github.com/nanotech-empa/aiidalab-alps-files/tree/591495b54d04ebd77d9a16b91e10f5b3d6ffdaac/uenv-recipes/daint/empa-itensor) and both Code definitions are in [catalog PR 17](https://github.com/nanotech-empa/aiidalab-alps-files/pull/17). |
| ORCA engine, plot/JSON, analysis and storage | Site ORCA 6.1.1 includes `orca_plot` and `orca_2json`. Use its matching Open MPI 4.1.1. Spack supplies `orca-character`, `orca-helpers` (storage and Dyson) and the rendering provider above. | The catalog has no licensed ORCA engine on Daint. The independent Block2 and quantum-energy workers are available there. |
| Gaussian | Site Gaussian 16. The [Tigu licensed software recipe](../spack/tigu-hali/tigu-site/README.md) places Gaussian and ORCA in versioned site directories and generates their modules. | Outside the configured Daint targets. |
| PythTB models, orbitals and Wannier functions | `pythtb-worker` 2.0.2. The builder needs read access to the pinned AiiDAlab-TB frontend source. | Outside scope. Run PythTB on Tigu or [localhost](runtime-installation.md). |

## Tigu shared installation

Follow the [Spack installation guide](../spack/tigu-hali/README.md) through preparation of the shared environment directory and compiler discovery. QE is already in the base environment. For the complete stack, run this block on the **build server** before the guide's first concretization. It selects the six quantum and ORCA packages and the twelve [scientific packages](../spack/tigu-hali/provider-specs.txt) from the same catalog checkout. Then continue with the guide's concretization, installation and module generation commands.

```bash
set -euo pipefail
cd "${EMPA_ENV:?}"
export SPACK_USER_CONFIG_PATH="$EMPA_ENV/build-config"
for spec in empa.quantum-energy@=2026.12.0 empa.fulqrum-cpu@=1.0.0rc1 \
            empa.block2-dmrg@=0.5.4 empa.itensor-spin@=0.4.3.dev0 \
            empa.orca-character@=2026.12.0 empa.orca-helpers@=2026.12.0
do
    "${SPACK_ROOT:?}/bin/spack" -e "$EMPA_ENV" add "$spec"
done
while IFS= read -r spec; do
    "$SPACK_ROOT/bin/spack" -e "$EMPA_ENV" add "$spec"
done < provider-specs.txt
```

Keep the shared version directory, modulefiles and `spack.lock` together. Then follow the [Tigu ORCA and Gaussian step](../spack/tigu-hali/tigu-site/README.md) to stage both licensed distributions and generate their modules. Tigu's site ORCA and the Spack QE build use different MPI stacks. Each job loads the module for its own executable.

## Daint images and rebuilds

The [Daint source inventory](../uenv-sources/daint/README.md) records image digests, recipe locations and dependency versions. The Daint column gives the image name and tag, or a link to its recipe with the tag beside it. Use the default view unless the entry specifies another one. For an EMPA image already promoted to the CSCS service, download it by its full registry name, for example `uenv image pull service::empa-model-native/2026.11:3075642581`. The [deployment matrix](deployment-matrix.md#built-daint-images) and the [catalog](../config.yml) record views and executable paths.

For a local inspection of an EMPA service-build recipe, run the following from the repository root. The script reads the recipe and reports its input files and their hashes. The remote root is the intended staging directory for a later build.

```sh
python3 scripts/build-daint-uenv.py \
  --recipe uenv-recipes/daint/empa-support \
  --label empa-support/2026.11-native@daint%gh200 \
  --remote-root /absolute/path/to/your/uenv-builds
```

Use the [build script](../scripts/build-daint-uenv.py) with `--execute` when submitting a service build of that recipe. Fulqrum GPU has separate build/distribution instructions and access requirements. CSCS maintains the upstream GH200 recipes for [Quantum ESPRESSO 7.5](https://github.com/eth-cscs/alps-uenv/tree/60229d09e4dc42dab6a57f057445b06a1b2620a9/recipes/quantumespresso/v7.5/gh200) and [CP2K 2026.2](https://github.com/eth-cscs/alps-uenv/tree/60229d09e4dc42dab6a57f057445b06a1b2620a9/recipes/cp2k/2026.2/gh200). Use the image tags in the table for the catalog configuration. AiiDA Code registration, scientific checks and second-user access have their own [acceptance record](cluster-providers.md).
