# Cluster providers and acceptance

Status on 4 December 2026. Existing Tigu modules were inspected under an
ordinary account. A successful job there establishes the capability of that
installation. Sasha owns the new Spack server, shared paths, module publication
and access permissions. Each shared provider needs a compute-node receipt on
Tigu and a separate receipt on Hali. Register verified paths in AiiDA only
after acceptance. On Daint the existing account can see the images listed
below. The active quantum-energy image is also listed in the service registry
as `service::empa-quantum/4d92f718:3075816173` (ID `328bca44c0489e5e`).
The Fulqrum GPU image (`e21e1bfa9d5ab429`) is in the current user's image
repository; service registry lookup found no matching entry. Check actual
pull/read access with a second group user, following the SPM tools arrangement.

| Provider and consumer | Daint evidence | Tigu evidence and shared delivery |
| --- | --- | --- |
| QE 7.5 for AiiDAlab-QE, its properties and Nanoribbons | Existing QE image. Catalog [#19](https://github.com/nanotech-empa/aiidalab-alps-files/pull/19) maps Nanoribbons alone to the shared pw, pp and projwfc registrations. | Same three AiiDA registrations for both apps. The old module passed Si SCF (Slurm 16076). The new Spack recipe checks 103 upstream executable targets, including the 15 AiiDAlab-QE commands, inside its own prefix. Shared build, prefix audit and two-rank SCF await installation. |
| ORCA quantum-energy CPU worker | Existing quantum uenv. Use the simulator and diagonalization checks below. | Current module used successfully in Slurm. Optional shared Spack recipe and deterministic [acceptance test](../spack/tigu-hali/verify-quantum-energy.py) available. |
| Fulqrum selected-CI eigensolver | Prior GPU calculation with distributed PRIMME on four GH200s. The account launcher uses the GNU/OpenMPI base plus the Fulqrum image. Group publication of the launcher and image still needs independent-user qualification. | The [shared CPU recipe and numerical tests](../spack/tigu-hali/README.md#fulqrum-cpu-on-the-shared-server) pin 1.0.0rc1 at b1620add. A fresh AiiDA run on the existing Tigu Code (16084), a clean user build (16085/16086) and a full Spack 1.2.2 installation (16088) reproduced both 512-determinant reference energies. Loading its generated Tcl module in a fresh Tigu job selected the correct prefix and passed the synthetic test (16090). Sasha’s final mount and Hali require separate acceptance. |
| ORCA DMRG with Block2 0.5.4 | The catalogued model-native uenv and block2main ran the ORCA app’s analytic singlet input on Daint (Slurm 5533338). The app’s result analysis found −2 Ha, occupations 2, 0, 0 and convergence after 26 sweeps. GUI submission and access by a second group user remain separate checks. | Existing module and older Block2 AiiDA jobs. The [Spack package and analytic compute test](../spack/tigu-hali/README.md#block2-dmrg-on-the-shared-server) use the locked 0.5.4 runtime. Tigu job 16089 verified both the existing module and a fresh Spack installation with the analytic test (−2 Ha, 26 sweeps). Final shared paths and Hali acceptance are pending. |
| Model Hamiltonians | Small spin-graph and Hubbard exact diagonalization use NumPy in the app. The remote DMRG and spectra drivers use Julia/ITensor. Catalog [#17](https://github.com/nanotech-empa/aiidalab-alps-files/pull/17) supplies a shared image tested on a four-site chain and its spectrum, paired with Setup [#30](https://github.com/nanotech-empa/aiidalab-empa-setup/pull/30). | Julia 1.12.6, the frozen engine and current modules are available in the existing deployment. Package these together for the new shared stack and repeat the ground-state/checkpoint/segment test. |
| CP2K and CP2K-SPM tools | CP2K 2026.2 and native SPM uenvs. Executable checks cover unfolding, overlap, sparse overlap and STM. | Existing CP2K/SPM module and versioned inputs. Build and qualify with matching MPI, data files and all four SPM commands. |
| Wannier90 and wan2skeaf | Dedicated Wannier90 4.0.4; QE/Wannier Si integration passed (5529668). The conversion uenv contains wan2skeaf. | Existing versioned Wannier90 4.0.3 and conversion recipes. Verify the v4 executable, its MPI and conversion from their shared prefixes. |
| BandUPpy, QE-PP PythonJob, Bader, Critic2, SKEAF, PPAFM, Phonopy, CubeHandler | Executable probes for the postprocess, support, Phonopy and rendering images. | Existing modules/locked recipes; qualify individual capabilities on the new stack. Include PythonJob imports, the Phonopy worker, and rendering without a display. |
| ORCA, plotting, JSON export, Dyson, tools, PDOS | No licensed Daint ORCA provider in the catalog. The standalone CPU quantum-energy worker can use an existing orbital export. | Reuse site ORCA 6.1.1 with Open MPI 4.1.1. orca_plot and orca_2json ship with ORCA. The existing helper recipe lists orca-tools and orca-dyson. Verify/provide orca-character (PDOS) separately before claiming complete remote coverage. |
| Gaussian and PythTB | Neither has a Daint provider in the current catalog. | Reuse site Gaussian and its access policy. PythTB has its own native module/recipe and prior app/Slurm coverage. Verify both appropriate paths after the handover. On Hali, confirm site licences and access for Gaussian and ORCA independently. |

## Quantum operations

The ORCA app discovers workers by their declared operations. Its modern
`quantum-energy/v1` worker uses qiskit-fermions for circuit generation and
Qiskit's CPU `quantum_info.Statevector` on the stored QPY for ideal sampling.
Aer is outside this path. The IBM Runtime dependency supports a separate
hardware mode. The full reference uses PySCF direct_spin1 FCI. The sampled
solver uses PySCF selected CI with separate handling for fully polarized
sectors. Fulqrum currently has its own AiiDA shell interface. Enabling it as
a user-selectable ORCA solver would be a separate application change.

The three older Edge jobs with the qiskit-statevector Code used the localhost
computer alias. Their stored drivers used Qiskit StatevectorSampler. The
December cluster test used the actual ORCA energy panel in a test notebook,
a stored orbital export and a new four-qubit circuit. Both GUI selections
used the same QPY. Tigu returned 100 counts of 0011 (Slurm 16078). Full and
sampled Tigu solves agreed within 1e-10 Ha on that fully polarized sector.
The original Daint submission exposed a scheduler directive ordering issue.
With [the ORCA fix](https://github.com/nanotech-empa/aiidalab-orca/pull/90)
the same QPY produced 100 counts of 0011 on Daint (Slurm 5533037).
Both AiiDA parsers finished successfully and reported zero hardware jobs.
The handover test uses
synthetic integrals and needs no existing AiiDA profile or vendor credentials.

The November Fulqrum CPU and GPU tests both reproduced two independent
energies in a 512-determinant space to the recorded precision. The larger
Daint job used 1,746,102 determinants and returned a residual of 8.0e-10 Ha
(Slurm 5477673). These are selected-determinant diagonalizations. Use the
original controlled reference data for site requalification. Keep research
inputs outside the software distribution. The current CPU and GPU launcher and
driver hashes matched their archived files when checked on both hosts.
