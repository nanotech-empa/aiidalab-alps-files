# Daint image sources

Use [the application index](../../docs/cluster-recipes.md) to choose a provider.
[images.json](images.json) maps the **14 inspected GH200 image labels** to
their immutable registry digests and recipe locations. For an EMPA bundle it
also records the SHA-256 of each recovered recipe input. All inputs for the
eight deployed `empa-*` recipes in this branch match their image metadata.
The ninth, [ITensor](https://github.com/nanotech-empa/aiidalab-alps-files/pull/17),
matches the recipe at the commit linked in the manifest. The three CSCS
entries link directly to their upstream GH200 recipe directories.

For a locally pulled image, obtain the metadata directory and SquashFS path
with `uenv image inspect --format '{meta} {sqfs}' IMAGE_ID`. Read
`recipe/` and `configure.json` in the metadata directory. For Stackinator
images, `unsquashfs -cat IMAGE.squashfs .spack-db/index.json` gives the
installed specs. The TSV files record package names, versions and DAG hashes,
including multiple versions from compiler bootstrapping. Images with
identical lists reference the same file. These are receipts for comparing
a later rebuild. The service supplies its target configuration and compiler
bootstrap environment.

## Phonopy 2.25.0

The catalog launches `/user-environment/env/default/bin/phonopy` from
`critic2/1.2:1952527021`, image ID `1171f720a451f61e`. Its embedded environment
declares Phonopy directly. Its installed graph contains Python 3.9.13,
Phonopy 2.25.0 and symfc 1.3.4. The separate Critic2 Code uses
`empa-support`. [Recovered recipe](../../uenv-recipes/daint/critic2-phonopy)
and [installed versions](spack-dags/critic2.tsv).

The compiler and environment YAML, repository namespace and all five
package overrides present in the installed graph were recovered byte for
byte. The other embedded overrides are identified by their hashes for
provenance. The historical configuration recorded the moving Spack ref
`releases/v0.23`. The rebuild pins its commit at the time of the image,
`2bfcc69fa870d3c6919be87593f22647981b648a`. The five selected source checksums were checked against the upstream release
archives or PyPI sdist metadata. The [188-node dependency graph](spack-dags/critic2-graph.json)
records concrete variants, compilers, architectures, dependency edges and
DAG hashes. Inspection found no original solver lockfile in this image.
Each custom source package declares its own version, checksum and licence. The recipe definitions retain
the Spack copyright and notices. Cray MPICH comes from the site.
[Spack notices](spack-notices/COPYRIGHT).

Print the rebuild plan from the catalog root:

```sh
python3 scripts/build-daint-uenv.py \
  --recipe uenv-recipes/daint/critic2-phonopy \
  --label critic2/1.2-rebuild@daint%gh200 \
  --remote-root /absolute/path/to/your/uenv-builds
```

At a later build window, the same command with `--execute` requests a new
service build. Compare the resulting spec list with the recorded TSV and
qualify it before changing a catalog registration.

## Fulqrum GPU and PythTB

The [Fulqrum GPU source kit](../../uenv-recipes/daint/fulqrum-gpu) stages the
public dependencies and builds the CUDA/PRIMME wheel against the identified
CSCS GNU/Open MPI image. The wheel, original filesystem and qualified group
candidate have separate historical checksums. A new build requires its own
qualification and a service owner to grant group access.

The [PythTB candidate](../../uenv-recipes/daint/empa-pythtb) uses the same
worker revision as Tigu. It stages eight modules from the public MIT-declared
worker and the existing catalog's SHA-256-pinned Python 3.12 ARM64 runtime.
The build saves the upstream author and licence declarations with the
software and retains the verified PythTB (GPL-3.0-or-later) and ASE
(LGPL-2.1-or-later) source archives. Its launcher will be
`/user-environment/native/pythtb/bin/empa-tb-worker`. To inspect the plan
use the command above with the PythTB recipe and label
`empa-pythtb/2.0.2@daint%gh200`. There is no Daint build, service tag or Code
for this candidate yet.

ORCA and Gaussian remain licensed Tigu site installations. Their vendor
artifacts are outside this source collection.
