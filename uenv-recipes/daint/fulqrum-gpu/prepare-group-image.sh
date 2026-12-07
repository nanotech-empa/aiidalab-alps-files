#!/usr/bin/env bash
# Stage a separate distributable candidate from the qualified binary image.
set -euo pipefail
umask 077
source_image=$(realpath -e -- "${1:?Original Fulqrum squashfs}")
dest=${2:?New private build directory}
kit=$(cd "$(dirname "$0")" && pwd)
printf '%s  %s\n' 4c176feb17de927a5e32c56dd611a1d0e3decfd21a2b357ccfc5ea7925a12c36 "$source_image" | sha256sum -c -
mkdir -- "$dest"
cd "$dest"
unsquashfs -no-progress -processors 4 -d tree "$source_image" > unpack.log
# Read access to the image file itself is controlled by the site. Portable
# internal modes allow entitled users to traverse the mounted image.
install -m 0755 "$kit/fulqrum" tree/bin/fulqrum
find tree -type d -exec chmod a+rx {} +
find tree -type f -exec chmod a+rX {} +
mksquashfs tree group.squashfs -all-root -noappend -no-progress -comp zstd -processors 4 > pack.log
sha256sum group.squashfs > SHA256SUMS
