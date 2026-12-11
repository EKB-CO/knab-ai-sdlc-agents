#!/usr/bin/env bash
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }
usage() { die "Usage: bash $0 user [--dry-run] | repository PROJECT_PATH [--dry-run]"; }
scope=${1:-}
[ "$#" -gt 0 ] || usage
shift
case "$scope" in
    user) target="${HOME:?HOME must be set}/.copilot" ;;
    repository)
        [ "$#" -gt 0 ] && [ -d "$1" ] || usage
        target="$(cd "$1" && pwd -P)/.github"
        shift
        ;;
    *) usage ;;
esac
dry_run=false
if [ "$#" -gt 0 ]; then
    [ "$1" = "--dry-run" ] || usage
    dry_run=true
    shift
fi
[ "$#" -eq 0 ] || usage
library="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"

assert_no_links() {
    local path=$1 ancestor=$1 links
    while [ -n "$ancestor" ]; do
        [ ! -L "$ancestor" ] || die "Linked paths are not supported: $ancestor"
        if [ "$ancestor" != "$path" ] && [ -e "$ancestor" ] && [ ! -d "$ancestor" ]; then
            die "Parent path is not a directory: $ancestor"
        fi
        [ "$ancestor" != "/" ] || break
        ancestor=${ancestor%/*}
    done
    if [ -d "$path" ]; then
        links=$(find "$path" -type l -print)
        [ -z "$links" ] || die "Linked assets are not supported: $path"
    fi
}

file_hash() {
    local result
    if command -v sha256sum >/dev/null; then
        result=$(sha256sum "$1") || return 1
    else
        result=$(shasum -a 256 "$1") || return 1
    fi
    printf '%s' "${result%% *}"
}

tree_records() {
    local path=$1 item relative hash line name offset=0 file_count=0 hash_lines
    local -a files
    files=()
    case "$path" in *$'\n'*|*$'\r'*|*\\*) die "Unsupported source path: $path" ;; esac
    find "$path" -print >/dev/null || return 1
    while IFS= read -r -d '' item; do
        relative=${item#"$path"/}
        case "$relative" in *$'\n'*|*$'\r'*|*$'\t'*|*\\*) die "Unsupported asset filename: $item" ;; esac
        if [ -d "$item" ]; then
            printf 'D:%s\n' "$relative"
        elif [ -f "$item" ]; then
            files+=("$item")
            file_count=$((file_count + 1))
        else
            die "Unsupported asset: $item"
        fi
    done < <(find "$path" -mindepth 1 -print0)
    while [ "$offset" -lt "$file_count" ]; do
        if command -v sha256sum >/dev/null; then
            hash_lines=$(sha256sum "${files[@]:offset:50}") || return 1
        else
            hash_lines=$(shasum -a 256 "${files[@]:offset:50}") || return 1
        fi
        while IFS= read -r line; do
            hash=${line%% *}
            [[ "$hash" =~ ^[0-9a-f]{64}$ ]] || die "Cannot parse file digest: $path"
            name=${line#"$hash "}
            case "$name" in ' '*|'*'*) name=${name:1} ;; *) die "Cannot parse file path: $path" ;; esac
            printf 'F:%s:%s\n' "${name#"$path"/}" "$hash"
        done <<< "$hash_lines"
        offset=$((offset + 50))
    done
}

fingerprint() {
    local signature result hash
    if [ -d "$1" ]; then
        signature=$(tree_records "$1" | LC_ALL=C sort) || return 1
    else
        hash=$(file_hash "$1") || return 1
        signature="F:$hash"
    fi
    if command -v sha256sum >/dev/null; then
        result=$(printf '%s' "$signature" | sha256sum) || return 1
    else
        result=$(printf '%s' "$signature" | shasum -a 256) || return 1
    fi
    printf '%s' "${result%% *}"
}

sources=()
destinations=()
markers=()
currents=()
expected=()
actions=()
agents=0
skills=0
assert_no_links "$library/.github/agents"
assert_no_links "$library/.github/skills"
for source in "$library"/.github/agents/*.agent.md; do
    [ -f "$source" ] || die "The source catalog must contain native agents."
    sources+=("$source")
    destinations+=("$target/agents/$(basename "$source")")
    agents=$((agents + 1))
done
for source in "$library"/.github/skills/*; do
    [ -d "$source" ] || continue
    [ -f "$source/SKILL.md" ] || die "Missing SKILL.md: $source"
    sources+=("$source")
    destinations+=("$target/skills/$(basename "$source")")
    skills=$((skills + 1))
done
[ "$skills" -gt 0 ] || die "The source catalog must contain skills."
state="$target/.knab-agents-state"
assert_no_links "$state"

# Preflight every bundle before creating any destination files.
for ((i=0; i<${#sources[@]}; i++)); do
    destination=${destinations[$i]}
    assert_no_links "$destination"
    marker="$state/$(basename "$(dirname "$destination")")/$(basename "$destination").sha256"
    assert_no_links "$marker"
    previous=""
    if [ -e "$marker" ]; then
        previous=$(cat "$marker") || die "Cannot read ownership record: $marker"
        [[ "$previous" =~ ^[0-9a-f]{64}$ ]] || die "Invalid ownership record: $marker"
    fi
    markers+=("$marker")
    source_fingerprint=$(fingerprint "${sources[$i]}") || die "Cannot fingerprint source: ${sources[$i]}"
    expected+=("$source_fingerprint")
    current=""
    action=Install
    if [ -e "$destination" ]; then
        current=$(fingerprint "$destination")
        if [ "$current" = "${expected[$i]}" ]; then
            action=Unchanged
        elif [ -n "$previous" ] && [ "$current" = "$previous" ]; then
            action=Update
        else
            die "Conflict: $destination. Preserve existing files and resolve differences before retrying."
        fi
    fi
    currents+=("$current")
    actions+=("$action")
done
for ((i=0; i<${#sources[@]}; i++)); do
    destination=${destinations[$i]}
    if "$dry_run"; then
        printf 'Would %s: %s\n' "${actions[$i]}" "$destination"
        continue
    fi
    assert_no_links "$destination"
    assert_no_links "${markers[$i]}"
    if [ -n "${currents[$i]}" ]; then
        [ -e "$destination" ] && [ "$(fingerprint "$destination")" = "${currents[$i]}" ] ||
            die "Destination changed during installation: $destination"
    else
        [ ! -e "$destination" ] || die "Destination appeared during installation: $destination"
    fi
    if [ "${actions[$i]}" != Unchanged ]; then
        mkdir -p "$(dirname "$destination")"
        mkdir -p "$state"
        stage=$(mktemp -d "$state/stage.XXXXXX")
        backup="$stage/backup"
        cp -R "${sources[$i]}" "$stage/bundle"
        [ "$(fingerprint "$stage/bundle")" = "${expected[$i]}" ] ||
            die "Staged copy verification failed: $stage"
        if [ "${actions[$i]}" = Update ]; then mv "$destination" "$backup"; fi
        if ! mv -n "$stage/bundle" "$destination"; then
            if [ -e "$backup" ] && [ ! -e "$destination" ]; then mv "$backup" "$destination"; fi
            die "Copy failed: $destination. Installation may be partial; inspect $stage"
        fi
        [ ! -e "$stage/bundle" ] && [ "$(fingerprint "$destination")" = "${expected[$i]}" ] ||
            die "Final copy verification failed: $destination. Inspect $stage"
        if [ -e "$backup" ]; then rm -r "$backup"; fi
        rmdir "$stage"
    fi
    mkdir -p "$(dirname "${markers[$i]}")"
    temporary_marker=$(mktemp "$(dirname "${markers[$i]}")/record.XXXXXX")
    printf '%s' "${expected[$i]}" > "$temporary_marker"
    mv -f "$temporary_marker" "${markers[$i]}"
    printf '%s: %s\n' "${actions[$i]}" "$destination"
done
printf 'Catalog: %s agent(s), %s skill(s). Destination: %s. Dry run: %s\n' "$agents" "$skills" "$target" "$dry_run"
