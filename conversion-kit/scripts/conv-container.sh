#!/usr/bin/env bash
# Run the conversion workstation (JDK 21, Node, Chromium, Copilot CLI) in a container.
#
#   bash conversion-kit/scripts/conv-container.sh build
#   bash conversion-kit/scripts/conv-container.sh up [--profile dotnet] [--profile mocks]    scratch Postgres (and more)
#   bash conversion-kit/scripts/conv-container.sh run --repo PATH [--workspace PATH] [--env NAME]... [-- command...]
#   bash conversion-kit/scripts/conv-container.sh down
#
# run mounts the original repository read-only at /source, a writable git clone of it at /work (default PATH-conv),
# and this library read-only at /kit. The library installer copies agents and skills for the container user at start.
# Copilot credentials are passed from your environment by name only (COPILOT_GITHUB_TOKEN, GH_TOKEN, GITHUB_TOKEN), plus
# any variable you name with --env (registry tokens, scratch database URLs). Values are never written to a file.
# CONV_ENGINE=podman uses Podman instead of Docker. Default command: copilot.
set -euo pipefail

lib="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
docker_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../docker" && pwd -P)"
engine="${CONV_ENGINE:-docker}"
image="${CONV_IMAGE:-conv-kit}"
network=conv-net

die() { printf '%s\n' "$*" >&2; exit 1; }
usage() { sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 1; }
command -v "$engine" >/dev/null || die "$engine is not installed (set CONV_ENGINE=podman for Podman)"

ensure_network() { "$engine" network inspect "$network" >/dev/null 2>&1 || "$engine" network create "$network" >/dev/null; }
compose() { "$engine" compose -f "$docker_dir/compose.scratch.yaml" "$@"; }

[ "$#" -gt 0 ] || usage
cmd=$1; shift

case "$cmd" in
    build)
        gradle_version="${GRADLE_VERSION:-}"
        if [ -z "$gradle_version" ]; then
            gradle_version=$(curl -fsSL https://services.gradle.org/versions/current | sed -n 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n 1)
        fi
        [ -n "$gradle_version" ] || die "Could not resolve the current Gradle version; set GRADLE_VERSION"
        "$engine" build -f "$docker_dir/Dockerfile" \
            --build-arg "GRADLE_VERSION=$gradle_version" \
            --build-arg "UID=$(id -u)" --build-arg "GID=$(id -g)" \
            -t "$image" "$docker_dir"
        ;;
    up)
        ensure_network
        compose "$@" up -d --wait
        ;;
    down)
        compose --profile dotnet --profile mocks down
        ;;
    run)
        repo=""; workspace=""; extra_env=(); command_args=()
        while [ "$#" -gt 0 ]; do
            case "$1" in
                --repo) [ "$#" -gt 1 ] || usage; repo=$2; shift 2 ;;
                --workspace) [ "$#" -gt 1 ] || usage; workspace=$2; shift 2 ;;
                --env) [ "$#" -gt 1 ] || usage; extra_env+=("$2"); shift 2 ;;
                --) shift; command_args=("$@"); break ;;
                *) usage ;;
            esac
        done
        [ -n "$repo" ] && [ -d "$repo" ] || die "--repo must be an existing directory"
        repo="$(cd "$repo" && pwd -P)"
        workspace="${workspace:-${repo}-conv}"
        if [ ! -d "$workspace" ]; then
            [ -d "$repo/.git" ] || die "$repo is not a git repository: create a writable copy yourself and pass --workspace"
            git clone --no-hardlinks "$repo" "$workspace"
            echo "created workspace $workspace (a clone of $repo)"
        fi
        workspace="$(cd "$workspace" && pwd -P)"
        [ "$workspace" != "$repo" ] || die "the workspace must not be the original repository"
        "$engine" image inspect "$image" >/dev/null 2>&1 || die "image $image not found: run build first"
        ensure_network

        args=(run --rm -it --network "$network"
            -v "$repo:/source:ro" -v "$workspace:/work" -v "$lib:/kit:ro"
            -v conv-copilot-home:/home/conv/.copilot -v conv-gradle-cache:/home/conv/.gradle
            -v conv-npm-cache:/home/conv/.npm -v conv-playwright:/ms-playwright
            -e CONV_SOURCE=/source)
        for name in COPILOT_GITHUB_TOKEN GH_TOKEN GITHUB_TOKEN ${extra_env[@]+"${extra_env[@]}"}; do
            [ -z "$name" ] || [ -z "${!name:-}" ] || args+=(-e "$name")
        done
        args+=("$image")
        [ "${#command_args[@]}" -eq 0 ] || args+=("${command_args[@]}")
        "$engine" "${args[@]}"
        echo "Review the result: git -C \"$workspace\" status   (branch conv/<slice>, folder .conversion/)"
        ;;
    *) usage ;;
esac
