# Cluster providers and acceptance

Initial inventory on 4 December 2026. See the [5 December results](#december-5-compute-node-acceptance) below. Existing Tigu modules were inspected under an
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
| Model Hamiltonians | Small spin-graph and Hubbard exact diagonalization use NumPy in the app. The remote DMRG and spectra drivers use Julia/ITensor. Catalog [#17](https://github.com/nanotech-empa/aiidalab-alps-files/pull/17) supplies a shared image tested on a four-site chain and its spectrum, paired with Setup [#30](https://github.com/nanotech-empa/aiidalab-empa-setup/pull/30). | The site module (16092) and an isolated Spack 1.2.2 build (16094) reproduced the Daint four-site reference. Both returned −1.6160254037844388 meV, completed all 12 spectral tasks and matched all 200 amplitudes within 3.1 × 10⁻¹⁵. [Package, fixtures and execution instructions](../spack/tigu-hali/README.md#juliaitensor-and-orca-orbital-analysis). |
| CP2K and CP2K-SPM tools | CP2K 2026.2 and native SPM uenvs. Executable checks cover unfolding, overlap, sparse overlap and STM. | Existing CP2K/SPM module and versioned inputs. Build and qualify with matching MPI, data files and all four SPM commands. |
| Wannier90 and wan2skeaf | Dedicated Wannier90 4.0.4; QE/Wannier Si integration passed (5529668). The conversion uenv contains wan2skeaf. | Existing versioned Wannier90 4.0.3 and conversion recipes. Verify the v4 executable, its MPI and conversion from their shared prefixes. |
| BandUPpy, QE-PP PythonJob, Bader, Critic2, SKEAF, PPAFM, Phonopy, CubeHandler | Executable probes for the postprocess, support, Phonopy and rendering images. | Existing modules/locked recipes; qualify individual capabilities on the new stack. Include PythonJob imports, the Phonopy worker, and rendering without a display. |
| ORCA, plotting, JSON export, Dyson, tools, PDOS | No licensed Daint ORCA provider in the catalog. The standalone CPU quantum-energy worker can use an existing orbital export. | Reuse site ORCA 6.1.1 with Open MPI 4.1.1. orca_plot and orca_2json ship with ORCA. The ORCA selection supplies a dedicated role-tagged orbital-character Code and a versioned storage/Dyson module with the compact parser. Two H₂ runs using the app workflow produced normalized SCF projections with both native helpers (16100/16101) and private Spack prefixes (16103/16104). Site licensing and execution on Hali are pending. |
| Gaussian and PythTB | Neither has a Daint provider in the current catalog. | Reuse site Gaussian and its access policy. PythTB has its own native module/recipe and prior app/Slurm coverage. Verify both appropriate paths after the handover. On Hali, confirm site licences and access for Gaussian and ORCA independently. |

## Tigu orbital-analysis qualification

The initial H₂ optimization (Slurm 16096) terminated normally in ORCA. Its
compact collector failed to import `aiida_orca` in the old helper environment
and the AiiDA child returned 311 before PDOS could start. The corrected
`orca-tools` carries the same pinned compact parser as the qualified localhost
recipe. Existing modulefiles, binaries and their receipts keep their previous
paths. Only the dedicated `orca-character` Code advertises the orbital-character
role. The catalog still uses Tigu's licensed ORCA 6.1.1 and Open MPI 4.1.1.

Both repeat workflows optimized H₂ from 0.78 Å using PBE0/def2-SVP, then
exported the converged orbitals with the site's `orca_2json`. The app selected
the helpers and returned PDOS status `ready`. The ten orbitals each have weights
for two atoms and seven angular channels. The maximum normalization error was
6.0 × 10⁻¹⁵. On 4001 energy points, the two atom-projected curves reproduced the
total DOS within 1.5 × 10⁻¹⁴ states/eV. The total integrated to 10 states. These
were application workflow and result-service tests under isolated AiiDA
profiles. The final mount, a second ordinary user's access and Hali still need
separate acceptance.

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

## December 5 compute-node acceptance

An ordinary account built twelve additional Spack 1.2.2 roots under a private
QA prefix on Tigu (jobs 16109, 16116 and 16119). In job 16120 each generated
Tcl module was loaded in its own shell, the executable was checked against
that root and all twelve probes passed. Job 16125 instantiated the final recipes.
Job 16126 repeated all twelve checks using the exact handover command and wrote
a host, concrete spec, module name and numerical result for each provider.
Job 16127 concretized all 19 roots together, including QE. The build baseline was Linux x86-64-v3,
glibc 2.31. Run [the same tests](../spack/tigu-hali/README.md#scientific-app-providers)
on the final Tigu mount. Repeat the checks for Hali-supported providers on Hali.
PythTB runs on Tigu and localhost only. The full application workflow
was exercised for the ITensor and PDOS cases below; the table records the exact
scope of the other checks.

| Provider | Compute-node result |
| --- | --- |
| CP2K 2026.2 and SPM tools | H₂ PBE, DZVP-MOLOPT-GTH, GTH-PBE-q1, two Open MPI 5.0.11 ranks, −1.165892755244394 Ha. Checked BASIS_MOLOPT, POTENTIAL and dftd3.dat. STM, overlap from wavefunctions, sparse overlap and unfolding each passed their command-line startup check. |
| Wannier90 4.0.3 | GaAs 2×2×2 preprocessing produced the neighbour list. Verified the matching MPI launcher version. |
| wan2skeaf 0.2.1 | Converted a synthetic periodic band to BXSF and computed its Fermi energy. |
| BandUPpy 1.0.0 | Loaded the isolated interpreter and constructed an identity-supercell unfolding object. |
| QE-PP PythonJob | Serialized and deserialized a callable with cloudpickle, imported VolumetricData and reduced a constant 6³ volume to 3³ with its value preserved. |
| Bader 1.0.5 | Integrated a synthetic Gaussian cube, 5.5677 electrons. |
| Critic2 1.6 | Read the crystal and density from the cube and completed its command file. |
| SKEAF 1.3.0 | Read the plugin-format configuration with `-rdcfg` and found a finite extremal orbit (180.1842 kT) on the test band. |
| PPAFM 0.4.1 | Checked four command interfaces and the shell launcher, then generated a finite, nonconstant LJ force grid. A second run (16121) independently returned 729 stored grid values. |
| Phonopy 4.10.0 | The AiiDA plugin supplies positional `aiida.in`. The new `phonopy-aiida` adapter passes it as a configuration file and supplies `phonopy.yaml`. With the two-atom force-constants fixture, three Γ modes were below 1e-7 THz in magnitude, and the other three were 4.1718111812 THz. |
| CubeHandler at 245db38 | Rendered a Gaussian cube to a nonuniform 320×320 PNG without a display. The tested launcher provisions a private writable XDG runtime directory for Mesa in a batch job. |
| PythTB 2.0.2 worker | Verified the frontend-matched engine fingerprint, solved a two-carbon dimer and checked both eigenvalues (−2.7 and +2.7 eV). |

**QE registration accounting.** The reviewed QE 7.5 distribution manifest has
103 QE-owned programs, 15 of which have an AiiDAlab-QE entry point. The current
Tigu catalog exposes five: pw, pp, projwfc, dos and pw2wannier90. The remaining
ten are cp, epw, hp, matdyn, neb, open_grid, ph, pw2gw, q2r and xspectra.
A query of the Edge profile found none of the 15 on its Tigu computers. In the
tested Edge interpreter the EPW and HP CalcJob entry points were absent. Check
their plugins before offering those Codes. The old Tigu QE prefix contained all
103 files and its two-rank Si job was 16076. The shared Spack QE prefix still
needs the distribution, MPI and SCF checks on the final installation. The
three shared keys for Nanoribbons remain pw, pp and projwfc. Daint uses the
same keys as AiiDAlab-QE per [catalog #19](https://github.com/nanotech-empa/aiidalab-alps-files/pull/19).

**App acceptance.** Edge's Model Hamiltonians GUI submitted the four-site
calculation 29f561fa-77cd-4573-9c42-38acf4714368. Tigu jobs 16106–16108
finished successfully. Search reopened the result and the site spectra
export matched the Daint reference for all 200 amplitudes within 1.89e-15.
ORCA's GUI reopened the H₂ workflow a89e163a-3e40-41e8-b747-3cec2bba06f6,
displayed the atom-resolved PDOS and exported the H1 projections. Both used
the dedicated QA computer. The current release of Setup offered the two
ITensor registrations on its separate target, `tigu-modules_free`. Applying
that plan on the shared site is pending. The [Edge browser protocol](https://github.com/nanotech-empa/openbis-local-microscopy/pull/21) records the Setup versions, computer labels, selections and exports.

**Daint GPU distribution.** The [group image and launcher procedure](../uenv-recipes/daint/fulqrum-gpu/README.md)
was exercised on four GH200s in 5536952. Service promotion and a pull and run
by a second entitled account remain pending. Hali hardware, access, shared
mounts and site ORCA/Gaussian licences require Sasha's confirmation.

## Daint rebuild sources recovered on 5 December

The [image source record](../uenv-sources/daint/README.md) maps each inspected
tag to its recipe and installed package versions. It includes the historical
Phonopy provider and the Fulqrum GPU source build. This inspection read
registry metadata and archived files.
