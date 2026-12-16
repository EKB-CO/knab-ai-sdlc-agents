#!/usr/bin/env bash
# Container entrypoint: install the library's agents and skills for the container user, then run the command.
# /kit is the library mounted read-only; /source the original repository (read-only); /work the writable workspace.
set -euo pipefail

if [ -f /kit/scripts/install-local-assets.sh ]; then
    bash /kit/scripts/install-local-assets.sh user || {
        echo "conv-entrypoint: library installation reported conflicts; continuing with what is installed" >&2
    }
fi

if [ -d /work/.git ] && [ -f /work/.git/HEAD ]; then
    git config --global --add safe.directory /work >/dev/null 2>&1 || true
fi

exec "$@"
