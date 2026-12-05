# Fulqrum GPU group distribution on Daint

The November image `fulqrum-gpu/1.0.0rc1:b1620add` (ID
`e21e1bfa9d5ab429`) and the GNU/Open MPI base `prgenv-gnu-openmpi/26.3:v1`
(ID `163f9629f9a98bc2`) ran the 512- and 1,746,102-determinant cases in
Slurm jobs 5477672 and 5477673. The GPU code uses one rank per GH200.
The original launcher lived under a user's home. The original mounted
directories had mode 0750 and the driver 0640, with group lp83.

On 5 December an ordinary Daint account ran `prepare-group-image.sh` in a
new private build directory (Slurm 5536949). The script verifies the original
SquashFS checksum, keeps the software and licences, includes the launcher at
`/user-tools/bin/fulqrum` and sets portable read/traverse modes inside the
candidate. Access to the image remains controlled by the service. The
qualified candidate's SquashFS SHA256 is
`f17b2dd165e79ff736e58cdbc6b9b7df2bd0c4bca19405ea222cdce27f28dc3f`.
The image and launcher ran on four GH200s with the base image in Slurm job
5536952. Both 512-determinant roots matched the independent reference to
the reported precision, both absolute vector overlaps were 1 within rounding,
and both residuals were below 8e-10 Ha.

**Service handover.** A registry maintainer assigns the destination and
access policy following the existing `service::cp2k-spm-tools` arrangement.
Verify the candidate checksum before promoting that artifact. Record the
returned service image ID (distinct from the filesystem SHA256), then ask a
second ordinary user to pull both images and repeat the calculation from a
fresh job. The service listed both SPM tools images on 5 December and had
no Fulqrum GPU entry. Use the group launcher after that acceptance.

```bash
# Ordinary account, private build. Keep the parent directory private.
bash prepare-group-image.sh "$QUALIFIED_SQUASHFS" "$NEW_CANDIDATE_DIRECTORY"

# Maintainer, after assignment of the service label and access.
cd "$NEW_CANDIDATE_DIRECTORY"
sha256sum -c SHA256SUMS
uenv image push ./group.squashfs "$APPROVED_SERVICE_DESTINATION"
```

Qualification used `sbatch --uenv=prgenv-gnu-openmpi/26.3:v1,/absolute/path/group.squashfs
--view=prgenv-gnu-openmpi:default` with four tasks and four GPUs.
The batch script called `/user-tools/bin/fulqrum --fcidump A2.FCIDUMP
--determinants a2-512.npy --roots 2`. Keep the reference inputs in the
authorized project space. Compare determinants by key before comparing
CI vector overlaps.
