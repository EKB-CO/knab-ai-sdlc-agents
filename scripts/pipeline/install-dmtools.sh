#!/usr/bin/env bash
# Install the dmtools-dart CLI for a pinned release into ~/.dmtools/bin (Linux).
#
#   install-dmtools.sh TAG
#
# Env: DMTOOLS_INSTALL_SHA256  optional sha256 of the release's install.sh; when set the
#                              download is rejected on mismatch (recommended for pinned runs).
# Prebuilt bundle needs no Dart SDK; it ships the binary plus the QuickJS library.
set -euo pipefail
tag="${1:?usage: install-dmtools.sh TAG}"
[ "$tag" != "latest" ] || { echo "install-dmtools: resolve 'latest' first (resolve-version.sh)" >&2; exit 1; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
url="https://github.com/epam/dmtools-dart/releases/download/${tag}/install.sh"
curl -fsSL "$url" -o "$tmp/install.sh" || { echo "install-dmtools: cannot download $url" >&2; exit 1; }
if [ -n "${DMTOOLS_INSTALL_SHA256:-}" ]; then
  echo "${DMTOOLS_INSTALL_SHA256}  $tmp/install.sh" | sha256sum -c - >/dev/null \
    || { echo "install-dmtools: install.sh checksum mismatch" >&2; exit 1; }
fi
bash "$tmp/install.sh" "$tag"
"$HOME/.dmtools/bin/dmtools" --version
