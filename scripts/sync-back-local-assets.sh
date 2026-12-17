#!/usr/bin/env bash
# Finds installed agents/skills edited in place and syncs them back to the library repo.
# macOS/Linux counterpart of sync-back-local-assets.ps1 (same fingerprints, same state layout).
#
# Usage: bash sync-back-local-assets.sh user|repository PROJECT_PATH [options]
#   (default)        no-write preview
#   --apply          copy modified bundles into this checkout (refuses on main/master)
#   --publish        branch from origin/<base> in a temp worktree, commit, push, open a DRAFT PR (needs git + gh)
#   --base NAME      base branch for --publish (default: main)
#   --branch NAME    branch name for --publish (default: sync/<user>-<timestamp>)
#   --title TEXT     PR title
#   --force          also take bundles that changed in the library since install (overwrites them)
#   --quiet          print nothing when in sync, one line when something differs (for reminders)
# Compatible with bash 3.2 (macOS default).
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }
usage() { die "Usage: bash $0 user | repository PROJECT_PATH  [--apply] [--publish] [--base NAME] [--branch NAME] [--title TEXT] [--force] [--quiet]"; }

[ "$#" -gt 0 ] || usage
scope=$1; shift
case "$scope" in
    user) target="${HOME:?HOME must be set}/.copilot" ;;
    repository)
        [ "$#" -gt 0 ] && [ -d "$1" ] || usage
        target="$(cd "$1" && pwd -P)/.github"; scope="$scope $(cd "$1" && pwd -P)"; shift ;;
    *) usage ;;
esac
apply=false; publish=false; force=false; quiet=false; base=main; branch=""; title=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --apply) apply=true ;;
        --publish) publish=true ;;
        --force) force=true ;;
        --quiet) quiet=true ;;
        --base) [ "$#" -gt 1 ] || usage; base=$2; shift ;;
        --branch) [ "$#" -gt 1 ] || usage; branch=$2; shift ;;
        --title) [ "$#" -gt 1 ] || usage; title=$2; shift ;;
        *) usage ;;
    esac
    shift
done
library="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
state="$target/.knab-agents-state"
[ -d "$state" ] || die "No install records at $state. Nothing was installed here by install-local-assets."

# ---- fingerprint: identical to install-local-assets.sh -----------------------------
file_hash() {
    local result
    if command -v sha256sum >/dev/null; then result=$(sha256sum "$1") || return 1
    else result=$(shasum -a 256 "$1") || return 1; fi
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
        if [ -d "$item" ]; then printf 'D:%s\n' "$relative"
        elif [ -f "$item" ]; then files+=("$item"); file_count=$((file_count + 1))
        else die "Unsupported asset: $item"; fi
    done < <(find "$path" -mindepth 1 -print0)
    while [ "$offset" -lt "$file_count" ]; do
        if command -v sha256sum >/dev/null; then hash_lines=$(sha256sum "${files[@]:offset:50}") || return 1
        else hash_lines=$(shasum -a 256 "${files[@]:offset:50}") || return 1; fi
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
    if [ -d "$1" ]; then signature=$(tree_records "$1" | LC_ALL=C sort) || return 1
    else hash=$(file_hash "$1") || return 1; signature="F:$hash"; fi
    if command -v sha256sum >/dev/null; then result=$(printf '%s' "$signature" | sha256sum) || return 1
    else result=$(printf '%s' "$signature" | shasum -a 256) || return 1; fi
    printf '%s' "${result%% *}"
}
no_links() { # $1 path
    [ ! -L "$1" ] || die "Linked paths are not supported: $1"
    if [ -d "$1" ]; then
        [ -z "$(find "$1" -type l -print)" ] || die "Linked assets are not supported: $1"
    fi
}

# ---- scan ---------------------------------------------------------------------------
modified=(); conflicts=(); unmanaged=(); unchanged=0
for group in agents skills; do
    [ -d "$target/$group" ] || continue
    for item in "$target/$group"/*; do
        [ -e "$item" ] || continue
        name=$(basename "$item")
        if [ "$group" = agents ]; then
            case "$name" in *.agent.md) [ -f "$item" ] || continue ;; *) continue ;; esac
        else
            [ -d "$item" ] || continue
        fi
        marker="$state/$group/$name.sha256"
        if [ ! -f "$marker" ]; then unmanaged+=("$group/$name"); continue; fi
        recorded=$(tr -d '[:space:]' < "$marker")
        [[ "$recorded" =~ ^[0-9a-f]{64}$ ]] || die "Invalid ownership record: $marker"
        no_links "$item"
        if [ "$(fingerprint "$item")" = "$recorded" ]; then unchanged=$((unchanged + 1)); continue; fi
        lib="$library/.github/$group/$name"
        if [ -e "$lib" ] && [ "$(fingerprint "$lib")" != "$recorded" ]; then conflicts+=("$group/$name")
        else modified+=("$group/$name"); fi
    done
done

# ${arr[@]} on an empty array fails under set -u in bash 3.2, so guard every expansion.
n_mod=${#modified[@]}; n_conf=${#conflicts[@]}; n_unm=${#unmanaged[@]}
if $quiet; then
    if [ $((n_mod + n_conf)) -gt 0 ]; then
        echo "knab-agents: $n_mod bundle(s) modified locally, $n_conf conflicting, not in the shared repo. Run: bash $library/scripts/sync-back-local-assets.sh $scope --publish"
    fi
    exit 0
fi
echo "Install: $target"
echo "Library: $library"
echo "Unchanged: $unchanged bundle(s)"
if [ "$n_mod" -gt 0 ];  then for b in "${modified[@]}";  do echo "Modified locally: $b"; done; fi
if [ "$n_conf" -gt 0 ]; then for b in "${conflicts[@]}"; do echo "CONFLICT (also changed in checkout): $b"; done; fi
if [ "$n_unm" -gt 0 ];  then for b in "${unmanaged[@]}"; do echo "Unmanaged (no install record, never copied): $b"; done; fi
if [ $((n_mod + n_conf)) -eq 0 ]; then echo "Nothing to sync back."; exit 0; fi

tocopy=()
if [ "$n_mod" -gt 0 ]; then tocopy=("${modified[@]}"); fi
if $force; then
    if [ "$n_conf" -gt 0 ]; then tocopy=(${tocopy[@]+"${tocopy[@]}"} "${conflicts[@]}"); fi
elif [ "$n_conf" -gt 0 ]; then
    echo "Conflicts are skipped. Merge them by hand, or pass --force to overwrite the checkout copy."
fi
if ! $apply && ! $publish; then
    echo "Preview only. Rerun with --apply to copy into the checkout, or --publish to branch, push and open a draft PR."
    exit 0
fi
[ "${#tocopy[@]}" -gt 0 ] || { echo "Only conflicts found; nothing to copy."; exit 0; }

copy_bundle() { # $1 rel (group/name)  $2 destination root containing .github/
    local src="$target/$1" dest="$2/.github/$1"
    no_links "$dest"
    rm -rf "$dest"
    mkdir -p "$(dirname "$dest")"
    cp -R "$src" "$dest"
    [ "$(fingerprint "$dest")" = "$(fingerprint "$src")" ] || die "Copy verification failed: $dest"
}

if ! $publish; then
    current=$(git -C "$library" rev-parse --abbrev-ref HEAD)
    case "$current" in main|master|HEAD) die "Checkout is on '$current'. Create a branch first: git -C \"$library\" switch -c feature/<role>-<topic>" ;; esac
    for b in "${tocopy[@]}"; do copy_bundle "$b" "$library"; echo "Copied back: $b"; done
    echo "Done on branch '$current'. Review with git diff, commit, rerun install-local-assets, then open a PR."
    exit 0
fi

# ---- publish: temp worktree, commit, push, draft PR ----------------------------------
command -v git >/dev/null && command -v gh >/dev/null || die "git and gh are required for --publish."
git -C "$library" fetch origin "$base" --quiet || die "git fetch origin $base failed."
[ -n "$branch" ] || branch="sync/$(id -un | tr '[:upper:]' '[:lower:]')-$(date +%Y%m%d-%H%M%S)"
worktree="$(mktemp -d "${TMPDIR:-/tmp}/knab-sync.XXXXXX")"
rmdir "$worktree"
git -C "$library" worktree add -b "$branch" "$worktree" "origin/$base" --quiet || die "Could not create worktree for $branch."
cleanup() { git -C "$library" worktree remove --force "$worktree" >/dev/null 2>&1 || true; }
trap cleanup EXIT

published=()
for b in "${tocopy[@]}"; do
    recorded=$(tr -d '[:space:]' < "$state/${b%%/*}/${b#*/}.sha256")
    wt="$worktree/.github/$b"
    if [ -e "$wt" ] && [ "$(fingerprint "$wt")" != "$recorded" ] && ! $force; then
        echo "Skipped (origin/$base changed it since install): $b"; continue
    fi
    copy_bundle "$b" "$worktree"
    git -C "$worktree" add -A -- ".github/$b"
    published+=("$b")
done
[ "${#published[@]}" -gt 0 ] || { echo "Nothing to publish."; exit 0; }

list=$(printf '%s, ' "${published[@]}"); list=${list%, }
[ -n "$title" ] || title="Sync local improvements: $list"
msg="$title"$'\n\n'"Bundles synced back from $target by sync-back-local-assets.sh:"
for b in "${published[@]}"; do msg+=$'\n'"- $b"; done
git -C "$worktree" commit -m "$msg" --quiet || die "git commit failed (no diff against base?)."
git -C "$worktree" push -u origin "$branch" --quiet || die "git push failed."
body="Auto-raised from local edits. Fill in the sections below before requesting review."$'\n\n'"Synced: $list"$'\n\n'
[ ! -f "$worktree/.github/PULL_REQUEST_TEMPLATE.md" ] || body+=$(cat "$worktree/.github/PULL_REQUEST_TEMPLATE.md")
( cd "$worktree" && gh pr create --base "$base" --head "$branch" --title "$title" --body "$body" --draft ) \
    || die "gh pr create failed. Branch $branch is already pushed."
echo "Draft PR created. Rerun install-local-assets after it merges (or after you pull the branch)."
