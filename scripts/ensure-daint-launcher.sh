#!/bin/bash
# The Daint Computer launches MPI Codes through ~/bin/mps-wrapper.sh.
# Keep account-specific launchers and publish the supplied one atomically.
set -eu
ssh -oBatchMode=yes -oStrictHostKeyChecking=yes "$1" '
    set -eu
    dest="$HOME/bin/mps-wrapper.sh"
    if [ -f "$dest" ] && [ -x "$dest" ]; then exit 0; fi
    if [ -e "$dest" ] || [ -L "$dest" ]; then
        echo "Existing $dest is not an executable file" >&2
        exit 1
    fi
    mkdir -p "$HOME/bin"
    temp=$(mktemp "$HOME/bin/.mps-wrapper-XXXXXXXX")
    cleanup() { rm -f "$temp"; }
    trap cleanup EXIT
    cat > "$temp"
    chmod 755 "$temp"
    ln -T "$temp" "$dest" || { test -f "$dest" && test -x "$dest"; }
' < "$(dirname "$0")/../mps-wrapper.sh"
