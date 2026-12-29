#!/usr/bin/env bash
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }
usage() {
    die "Usage: bash $0 user [--dry-run] | repository PROJECT_PATH [--dry-run] | headless PROJECT_PATH [--exclude NAME]... [--dry-run]"
}
scope=${1:-}
[ "$#" -gt 0 ] || usage
shift
dry_run=false
extra_excludes=()
case "$scope" in
    user) target="${HOME:?HOME must be set}/.copilot" ;;
    repository)
        [ "$#" -gt 0 ] && [ -d "$1" ] || usage
        target="$(cd "$1" && pwd -P)/.github"
        shift
        ;;
    headless)
        [ "$#" -gt 0 ] && [ -d "$1" ] || usage
        project="$(cd "$1" && pwd -P)"
        target="$project/.github"
        shift
        while [ "$#" -gt 0 ]; do
            case "$1" in
                --dry-run) dry_run=true ;;
                --exclude) [ "$#" -gt 1 ] || usage; extra_excludes+=("$2"); shift ;;
                *) usage ;;
            esac
            shift
        done
        ;;
    *) usage ;;
esac
if [ "$scope" != headless ] && [ "$#" -gt 0 ]; then
    [ "$1" = "--dry-run" ] || usage
    dry_run=true
    shift
fi
[ "$#" -eq 0 ] || usage
library="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
# The catalog is .github/ plus the Java team's java/ (absent in a vendored library). Both install to the same places.
roots=("$library/.github")
[ ! -d "$library/java" ] || roots+=("$library/java")
[ "$target" != "$library/.github" ] || die "The library itself cannot be the target project: $library"

# Source path of a catalog unit such as skills/convert. A unit exists in one root only.
asset_source() {
    local root
    for root in "${roots[@]}"; do
        if [ -e "$root/$1" ]; then printf '%s' "$root/$1"; return 0; fi
    done
    die "Missing source asset: $1"
}
assert_single_source() {
    [ "${#roots[@]}" -lt 2 ] || [ ! -e "${roots[0]}/$1" ] || [ ! -e "${roots[1]}/$1" ] ||
        die "Asset exists in both .github/ and java/: $1. Keep only one."
}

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

# ---- headless mode -------------------------------------------------------------------
# Copies the shared catalog (agents, skills, instructions) into PROJECT/.github for a CI run,
# minus .github/headless-excluded.txt and --exclude entries. Repo-committed (git-tracked)
# paths always win and are skipped. Copied paths are git-excluded; copies from earlier runs
# that are no longer wanted are removed using the recorded manifest.
headless_run() {
    local src="$library/.github" manifest="$target/.knab-headless-manifest"
    local begin='# knab-headless begin' end='# knab-headless end'
    local root from excl_file exclude_path line rel e name1 name2 dest unit_kind used=" " i
    local -a excludes=() units=() prev=() copied=() skipped=() excluded=() removed=() keep=()
    local agents_n=0 skills_n=0 files_n=0

    git -C "$project" rev-parse --git-dir >/dev/null 2>&1 || die "Not a git work tree: $project"
    for root in "${roots[@]}"; do
        assert_no_links "$root/agents"
        assert_no_links "$root/skills"
        assert_no_links "$root/instructions"
    done
    [ ! -L "$target" ] || die "Linked paths are not supported: $target"
    [ ! -e "$target" ] || [ -d "$target" ] || die "Parent path is not a directory: $target"
    [ ! -L "$manifest" ] || die "Linked paths are not supported: $manifest"

    # Exclusions: library manifest + command line. Names or .github-relative paths.
    if [ -f "$src/headless-excluded.txt" ]; then
        while IFS= read -r line || [ -n "$line" ]; do
            line=${line%$'\r'}; line=${line%%#*}
            line="${line#"${line%%[![:space:]]*}"}"; line="${line%"${line##*[![:space:]]}"}"
            [ -z "$line" ] || excludes+=("$line")
        done < "$src/headless-excluded.txt"
    fi
    for line in ${extra_excludes[@]+"${extra_excludes[@]}"}; do excludes+=("$line"); done
    for i in "${!excludes[@]}"; do
        e=${excludes[$i]}; e=${e#./}; e=${e#.github/}; e=${e%/}
        excludes[$i]=$e
    done

    # Catalog units: agent files, skill directories, individual instruction files.
    for root in "${roots[@]}"; do
        for line in "$root"/agents/*.agent.md; do
            if [ ! -f "$line" ]; then
                [ "$root" != "$src" ] || die "The source catalog must contain native agents."
                continue
            fi
            units+=("agents/$(basename "$line")")
        done
        for line in "$root"/skills/*; do
            [ -d "$line" ] || continue
            [ -f "$line/SKILL.md" ] || die "Missing SKILL.md: $line"
            units+=("skills/$(basename "$line")")
        done
        [ "$root" != "$src" ] || [ -n "$(ls "$src/skills" 2>/dev/null)" ] || die "The source catalog must contain skills."
        if [ -d "$root/instructions" ]; then
            while IFS= read -r -d '' line; do
                units+=("instructions/${line#"$root/instructions/"}")
            done < <(find "$root/instructions" -type f -print0 | LC_ALL=C sort -z)
        fi
    done
    for rel in "${units[@]}"; do assert_single_source "$rel"; done

    # Previous run's manifest (units it copied).
    if [ -f "$manifest" ]; then
        while IFS= read -r line || [ -n "$line" ]; do
            case "$line" in ''|'#'*) ;; *) prev+=("$line") ;; esac
        done < "$manifest"
    fi
    exclude_path="$(git -C "$project" rev-parse --git-path info/exclude)"
    case "$exclude_path" in /*|?:*) ;; *) exclude_path="$project/$exclude_path" ;; esac

    for rel in "${units[@]}"; do
        name1=""; name2=""
        case "$rel" in
            agents/*) name1=$(basename "$rel" .agent.md); name2=$(basename "$rel") ;;
            skills/*) name1=${rel#skills/} ;;
        esac
        local hit=false
        for i in "${!excludes[@]}"; do
            e=${excludes[$i]}
            if [ "$rel" = "$e" ] || [ "$name1" = "$e" ] || [ "$name2" = "$e" ]; then hit=true
            else case "$rel" in "$e"/*) hit=true ;; esac; fi
            if "$hit"; then used="$used$i "; break; fi
        done
        if "$hit"; then excluded+=("$rel"); continue; fi
        dest="$target/$rel"
        if [ -n "$(git -C "$project" ls-files -- ".github/$rel")" ]; then
            skipped+=("$rel"); printf '::warning::install-local-assets: project-owned (tracked) .github/%s wins; shared copy skipped\n' "$rel"
            continue
        fi
        if [ -e "$dest" ] && ! headless_owned "$rel"; then
            skipped+=("$rel"); printf '::warning::install-local-assets: untracked project file .github/%s exists; shared copy skipped\n' "$rel"
            continue
        fi
        keep+=("$rel")
    done
    for e in "${!excludes[@]}"; do
        case "$used" in *" $e "*) ;; *) printf '::warning::install-local-assets: exclusion matches nothing: %s\n' "${excludes[$e]}" ;; esac
    done

    # Stale copies from earlier runs: untracked units no longer wanted.
    for rel in ${prev[@]+"${prev[@]}"}; do
        case " ${keep[*]-} " in *" $rel "*) continue ;; esac
        [ -e "$target/$rel" ] || continue
        [ -z "$(git -C "$project" ls-files -- ".github/$rel")" ] || continue
        removed+=("$rel")
    done

    for rel in ${removed[@]+"${removed[@]}"}; do
        if "$dry_run"; then printf 'Would Remove stale: %s\n' "$target/$rel"; continue; fi
        headless_assert_dest "$rel"
        rm -rf "${target:?}/$rel"
        headless_prune_empty "$(dirname "$target/$rel")"
        printf 'Removed stale: %s\n' "$target/$rel"
    done
    for rel in "${keep[@]}"; do
        dest="$target/$rel"
        if "$dry_run"; then printf 'Would Copy: %s\n' "$dest"; copied+=("$rel"); continue; fi
        headless_assert_dest "$rel"
        rm -rf "$dest"
        mkdir -p "$(dirname "$dest")"
        from=$(asset_source "$rel") || exit 1
        cp -R "$from" "$dest"
        [ "$(fingerprint "$dest")" = "$(fingerprint "$from")" ] || die "Copy verification failed: $dest"
        copied+=("$rel")
        printf 'Copied: %s\n' "$dest"
    done
    for rel in ${copied[@]+"${copied[@]}"}; do
        case "$rel" in agents/*) agents_n=$((agents_n+1)) ;; skills/*) skills_n=$((skills_n+1)) ;; *) files_n=$((files_n+1)) ;; esac
    done

    if ! "$dry_run"; then
        local revision legacy="$target/.knab-materialized"
        revision="$(git -C "$library" -c safe.directory='*' rev-parse HEAD 2>/dev/null || echo unknown)"
        if [ -f "$legacy" ] && [ -z "$(git -C "$project" ls-files -- .github/.knab-materialized)" ]; then rm -f "$legacy"; fi
        mkdir -p "$target"
        {
            printf '# knab-ai-sdlc-agents headless materialization (managed; do not edit)\n'
            printf '# library=%s\n# revision=%s\n' "$library" "$revision"
            for rel in ${copied[@]+"${copied[@]}"}; do printf '%s\n' "$rel"; done
        } > "$manifest"
        mkdir -p "$(dirname "$exclude_path")"
        touch "$exclude_path"
        local tmp; tmp=$(mktemp "$(dirname "$exclude_path")/exclude.XXXXXX")
        awk -v b="$begin" -v e="$end" '$0==b{skip=1;next} $0==e{skip=0;next} !skip' "$exclude_path" > "$tmp"
        {
            printf '%s\n' "$begin"
            printf '/.github/.knab-headless-manifest\n'
            for rel in ${copied[@]+"${copied[@]}"}; do printf '/.github/%s\n' "$rel"; done
            printf '%s\n' "$end"
        } >> "$tmp"
        cat "$tmp" > "$exclude_path"; rm -f "$tmp"
        if [ "${#copied[@]}" -gt 0 ]; then
            local dirty
            dirty=$(git -C "$project" status --porcelain --untracked-files=all -- .github/.knab-headless-manifest "${copied[@]/#/.github/}")
            [ -z "$dirty" ] || die "Copied assets show up in git status:
$dirty"
        fi
        printf 'Revision: %s\n' "$revision"
    fi
    printf 'Headless: %s agent(s), %s skill(s), %s instruction file(s) copied; %s skipped (project-owned), %s excluded, %s stale removed. Destination: %s. Dry run: %s\n' \
        "$agents_n" "$skills_n" "$files_n" "${#skipped[@]}" "${#excluded[@]}" "${#removed[@]}" "$target" "$dry_run"
}

# A destination we may overwrite/remove: listed in the previous manifest, or (legacy
# materializer) covered by a /.github/... line in .git/info/exclude.
headless_owned() {
    local rel=$1 p
    for p in ${prev[@]+"${prev[@]}"}; do [ "$p" != "$rel" ] || return 0; done
    p=".github/$rel"
    while [ "$p" != "." ] && [ "$p" != ".github" ]; do
        ! grep -qxF "/$p" "$exclude_path" 2>/dev/null || return 0
        p=$(dirname "$p")
    done
    return 1
}

headless_assert_dest() {
    local rel=$1 path="$target/$1"
    while [ "$path" != "$target" ] && [ "${#path}" -gt "${#target}" ]; do
        [ ! -L "$path" ] || die "Linked paths are not supported: $path"
        path=$(dirname "$path")
    done
    if [ -d "$target/$rel" ] && [ -n "$(find "$target/$rel" -type l -print)" ]; then
        die "Linked assets are not supported: $target/$rel"
    fi
}

headless_prune_empty() {
    local dir=$1
    while [ "$dir" != "$target" ] && [ "${#dir}" -gt "${#target}" ] && [ -d "$dir" ] && [ -z "$(ls -A "$dir")" ]; do
        rmdir "$dir"; dir=$(dirname "$dir")
    done
}

if [ "$scope" = headless ]; then
    headless_run
    exit 0
fi

sources=()
destinations=()
markers=()
currents=()
expected=()
actions=()
agents=0
skills=0
for root in "${roots[@]}"; do
    assert_no_links "$root/agents"
    assert_no_links "$root/skills"
    for source in "$root"/agents/*.agent.md; do
        if [ ! -f "$source" ]; then
            [ "$root" != "$library/.github" ] || die "The source catalog must contain native agents."
            continue
        fi
        assert_single_source "agents/$(basename "$source")"
        sources+=("$source")
        destinations+=("$target/agents/$(basename "$source")")
        agents=$((agents + 1))
    done
    for source in "$root"/skills/*; do
        [ -d "$source" ] || continue
        [ -f "$source/SKILL.md" ] || die "Missing SKILL.md: $source"
        assert_single_source "skills/$(basename "$source")"
        sources+=("$source")
        destinations+=("$target/skills/$(basename "$source")")
        skills=$((skills + 1))
    done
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
