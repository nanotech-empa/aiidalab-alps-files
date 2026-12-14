# SIESTA 5.4.2

The localhost recipes install the native Linux ARM64 or Intel/AMD executable.
OpenMPI is a checked shared dependency: an existing compatible CP2K/QE provider
is reused, otherwise one versioned OpenMPI prefix is installed for consumers to
share. SIESTA contains no private OpenMPI package. The executable and MPI
launchers select explicit library paths; shell defaults and existing Codes are
not changed. Existing consumers retain the provider recorded in their receipt.

The two architectures use exactly the OpenMPI 5.0.11 package identities already
selected by the CP2K catalog. Their other dependencies are locked independently.
ORCA's distribution-specific OpenMPI 4.1.8 remains a separate compatibility case.
Existing immutable CP2K/QE installations are preserved; adopting the shared
dependency mechanism in their future recipes is a separate qualification step.

In EMPA Setup select the SIESTA app and Localhost. It selects `local_siesta`,
the architecture-specific recipe and the `siesta.siesta` calculation plugin.
The app/plugin belongs in the AiiDAlab Python interpreter; the native recipes
install neither AiiDA nor an additional application Python environment.

## Shared Spack installation for Sasha

The SIESTA overlay and acceptance checks live in `spack/tigu-hali/`.
The full [Tigu deployment kit](https://github.com/nanotech-empa/aiidalab-alps-files/pull/20)
is maintained separately. When staging that kit, copy the SIESTA package
into its existing `spack_repo/empa/packages/` directory and include
`verify-siesta.py` and `siesta-check/` alongside `spack_repo/`. Keep the kit's
pinned Spack 1.2.2, builtin repository, glibc 2.31 build userspace and x86-64-v3
target. Add this root to the new shared environment **before concretization**.

```bash
"$SPACK_ROOT/bin/spack" -e "$EMPA_ENV" add \
  'empa.siesta@=5.4.2+mpi+netcdf build_system=cmake ^openmpi@=5.0.10 ^libxc@=7.0.0'
"$SPACK_ROOT/bin/spack" -e "$EMPA_ENV" concretize
"$SPACK_ROOT/bin/spack" -e "$EMPA_ENV" spec -Il empa.siesta
"$SPACK_ROOT/bin/spack" -e "$EMPA_ENV" install --use-buildcache=never
"$SPACK_ROOT/bin/spack" -e "$EMPA_ENV" module tcl refresh --yes-to-all
```

SIESTA and source-built QE select
the same OpenMPI dependency under the unified concretizer. Record `spack.lock`,
the package and MPI prefixes, and the generated module name with the installation.

The overlay inherits the pinned builtin SIESTA recipe and source checksum. It
adds the upstream GCC 14–16 linking workaround missing from that snapshot,
requires libxc's Fortran interface, enables NetCDF/libxc, and disables FLOOK as
in the original app image. Host-specific optimization is disabled so a newer
build server cannot silently override the kit's execution-host target.

After loading the generated SIESTA module in a fresh allocated compute-node
shell, run the following with the actual immutable prefixes:

```bash
python3 /path/to/kit/verify-siesta.py \
  --prefix /absolute/siesta/prefix --mpi-prefix /absolute/openmpi/prefix
```

It verifies module resolution, SIESTA/MPI versions, linked MPI libraries, and
PSF/PSML silicon SCFs at one and two ranks. Energies are compared within each
pseudopotential family; different pseudopotentials are not an energy reference
for each other. The fixtures retain upstream origin, hashes and licence notices.

Sasha still supplies the final shared prefixes, module path and permissions.
Tigu Code registration must use those accepted paths. This change does not
register a private QA prefix or claim a shared-site installation has occurred.

## Validation scope

On December 8, 2026, native ARM64 SIESTA 5.4.2 passed the installer checks and
AiiDA `SiestaBaseWorkChain` runs for PSF and PSML at one and two ranks. Each pair
agreed in energy and forces within 1e-7 eV and eV/Ang, respectively. These small
checks validate installation, MPI and parsing, not convergence for research.

The Intel/AMD package closure is resolved and the setup plan is tested. Native
Intel/AMD execution, the Spack build, Tigu module checks and shared-user access
remain separate acceptance requirements. See the accompanying PR for current
test results and remaining work.
