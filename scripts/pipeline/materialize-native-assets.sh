#!/usr/bin/env bash
# Thin wrapper: the shared library owns the copy logic (headless mode of its installer).
#
#   bash .dmtools/scripts/materialize-native-assets.sh [LIBRARY_DIR] [PROJECT_DIR] [installer options...]
#
# LIBRARY_DIR  checkout of knab-ai-sdlc-agents (default .knab-agents)
# PROJECT_DIR  project root = the leg's cwd (default .)
# Extra options go to the installer, e.g. --exclude net-to-java-migration, --dry-run.
# Repo-committed .github files win over shared ones; see the library README (headless mode).
set -euo pipefail
lib="${1:-.knab-agents}"
proj="${2:-.}"
[ "$#" -ge 2 ] && shift 2 || shift "$#"
installer="$lib/scripts/install-local-assets.sh"
[ -f "$installer" ] || { echo "materialize-native-assets: $installer not found (library checkout missing or too old for headless mode)" >&2; exit 1; }
bash "$installer" headless "$proj" "$@"
