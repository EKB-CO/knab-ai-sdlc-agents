#!/usr/bin/env bash
# Install the GitHub Copilot CLI at a pinned version into ~/.npm-global (Linux, needs Node).
#   install-copilot-cli.sh VERSION
set -euo pipefail
v="${1:?usage: install-copilot-cli.sh VERSION}"
[ "$v" != "latest" ] || { echo "install-copilot-cli: resolve 'latest' first (resolve-version.sh)" >&2; exit 1; }
npm install -g --prefix "$HOME/.npm-global" "@github/copilot@${v}"
"$HOME/.npm-global/bin/copilot" --version
