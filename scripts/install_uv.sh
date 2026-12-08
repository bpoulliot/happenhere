#!/bin/sh
# Install uv at a pinned version, checked against a pinned sha256 (roadmap 37, ~/docker I320).
#
#   UV_VERSION=<x.y.z> UV_INSTALLER_SHA256=<hex> scripts/install_uv.sh [install-dir]
#
# Used by every CI job that needs uv and by the Dockerfile, so the
# pin is checked the same way everywhere. The values live in the workflows' `env:`
# and the Dockerfile's ARGs; scripts/bump_pins.py moves them all together and
# tests/test_ci_pins.py holds them equal.
#
# Two checks, one pin: the versioned installer (astral.sh/uv/<ver>/install.sh, the
# release's own `uv-installer.sh`) is compared with UV_INSTALLER_SHA256 before it
# runs, and that installer carries the sha256 of every release tarball and verifies
# the one it downloads. So a pinned installer hash pins the binary too.
set -eu

: "${UV_VERSION:?UV_VERSION is not set}"
: "${UV_INSTALLER_SHA256:?UV_INSTALLER_SHA256 is not set}"
dir="${1:-$HOME/.local/bin}"

tmp=$(mktemp -d)
curl -fsSL --retry 3 -o "$tmp/install.sh" "https://astral.sh/uv/${UV_VERSION}/install.sh"
echo "${UV_INSTALLER_SHA256}  $tmp/install.sh" | sha256sum -c -
UV_INSTALL_DIR="$dir" UV_NO_MODIFY_PATH=1 sh "$tmp/install.sh"
rm -rf "$tmp"

got=$("$dir/uv" --version)
case "$got" in
    "uv ${UV_VERSION}"|"uv ${UV_VERSION} "*) echo "$got" ;;
    *) echo "install_uv: wanted uv ${UV_VERSION}, got: $got" >&2; exit 1 ;;
esac

# In a workflow, put it on PATH for the steps after this one.
if [ -n "${GITHUB_PATH:-}" ]; then
    echo "$dir" >> "$GITHUB_PATH"
fi
