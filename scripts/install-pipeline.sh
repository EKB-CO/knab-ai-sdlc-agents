#!/usr/bin/env bash
# Wrapper: python scripts/install_pipeline.py PROJECT_PATH --values FILE [--mode vendored|referenced] [--stack java|angular] [--dry-run]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
for py in python3 python; do command -v "$py" >/dev/null 2>&1 && exec "$py" "$here/install_pipeline.py" "$@"; done
echo "Python 3 is required for the pipeline installer" >&2; exit 1
