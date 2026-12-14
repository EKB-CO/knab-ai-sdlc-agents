#!/usr/bin/env bash
# Preflight for headless Copilot legs: are the native agents and skills really present and
# discoverable from the leg's working directory? Run AFTER materialize-native-assets.sh (library
# headless mode) and AFTER the model backend is configured (COPILOT_MODEL / COPILOT_PROVIDER_* or
# COPILOT_GITHUB_TOKEN in the env).
#
#   bash .dmtools/scripts/preflight-skills.sh [SKILL ...]      (default skill: java-best-practices)
#
# Expected agents: PREFLIGHT_AGENTS (space separated, may be empty).
# Factory-only assets (library .github/headless-excluded.txt) must NOT be present.
# 1. File check (always): agent files / SKILL.md exist with a matching `name:`; excluded assets absent.
# 2. Live check (PREFLIGHT_SKILLS_LIVE != false): runs the Copilot CLI once, non-interactively,
#    in this cwd and asks which agents and skills it sees; every expected one must be named.
#    This costs one small model request.
# PREFLIGHT_SKILLS_STRICT=false downgrades a failed LIVE check to a warning (file checks stay fatal).
set -uo pipefail

skills=("$@"); [ "${#skills[@]}" -gt 0 ] || read -r -a skills <<< "${PREFLIGHT_SKILLS:-}"
[ "${#skills[@]}" -gt 0 ] || [ -n "${PREFLIGHT_SKILLS+x}" ] || { echo "preflight-skills: pass skill names or set PREFLIGHT_SKILLS (may be empty)" >&2; exit 1; }
read -r -a agents <<< "${PREFLIGHT_AGENTS:-}"
strict="${PREFLIGHT_SKILLS_STRICT:-true}"
live="${PREFLIGHT_SKILLS_LIVE:-true}"
lib="${KNAB_AGENTS_DIR:-.knab-agents}"
fail() { echo "preflight-skills: $*" >&2; exit 1; }

echo "preflight-skills: cwd=$(pwd)"
for s in "${skills[@]}"; do
  f=".github/skills/$s/SKILL.md"
  [ -f "$f" ] || fail "missing $f (run materialize-native-assets.sh first)"
  grep -q "^name: $s\$" "$f" || fail "$f has no 'name: $s' frontmatter"
  echo "  file ok: $f"
done
for a in ${agents[@]+"${agents[@]}"}; do
  f=".github/agents/$a.agent.md"
  [ -f "$f" ] || fail "missing $f (library too old, or the project shadows it without it)"
  grep -q "^name: $a\$" "$f" || fail "$f has no 'name: $a' frontmatter"
  echo "  file ok: $f"
done

# Factory-only assets must not be shipped to headless legs (unless the project itself tracks them).
forbidden=(ai-sdlc-factory-agent dmtools-dart dmtools-java)
if [ -f "$lib/.github/headless-excluded.txt" ]; then
  forbidden=()
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%%#*}"; line="$(echo "$line" | tr -d '\r' | xargs)"
    case "$line" in ''|*/*) ;; *) forbidden+=("$line") ;; esac
  done < "$lib/.github/headless-excluded.txt"
fi
for n in "${forbidden[@]}"; do
  for p in ".github/agents/$n.agent.md" ".github/skills/$n"; do
    if [ -e "$p" ] && [ -z "$(git ls-files -- "$p" 2>/dev/null)" ]; then fail "factory-only asset must not be present in headless runs: $p"; fi
  done
done
echo "  factory-only assets absent (${#forbidden[@]} checked)"

[ "${#skills[@]}" -gt 0 ] || [ "${#agents[@]}" -gt 0 ] || { echo "preflight-skills: nothing expected; live check skipped"; exit 0; }
[ "$live" = "false" ] && { echo "preflight-skills: live check disabled"; exit 0; }
command -v copilot >/dev/null || fail "copilot CLI not on PATH"

# Always show what the backend offers (no model call), so "model not available" is self-explaining
bash "$(dirname "${BASH_SOURCE[0]}")/list-models.sh" || true

model_args=(); [ -n "${COPILOT_MODEL:-}" ] && model_args=(--model "$COPILOT_MODEL")
prompt="List the names of the custom agents and of the agent skills that are available to you in this working directory. Reply with only the names, one per line, as 'agent: <name>' or 'skill: <name>'. Do not use any tool and do not read any file."
out="$(mktemp)"
timeout "${PREFLIGHT_SKILLS_TIMEOUT:-180}" copilot "${model_args[@]}" -p "$prompt" >"$out" 2>&1
code=$?
echo "preflight-skills: copilot exit=$code, model=${COPILOT_MODEL:-default}"
missing=()
for s in "${skills[@]}" ${agents[@]+"${agents[@]}"}; do grep -qi -- "$s" "$out" || missing+=("$s"); done
if [ "$code" -ne 0 ] || [ "${#missing[@]}" -gt 0 ]; then
  echo "---- copilot output (first 40 lines) ----"; head -40 "$out"; echo "-----------------------------------------"
  echo "model=${COPILOT_MODEL:-default}: if the error says the model is unavailable, pick an id from the list-models output above"
  msg="live discovery failed (exit=$code, missing: ${missing[*]:-none})"
  if [ "$strict" = "false" ]; then echo "::warning::preflight-skills: $msg"; rm -f "$out"; exit 0; fi
  rm -f "$out"; fail "$msg"
fi
for n in "${forbidden[@]}"; do
  ! grep -qi -- "$n" "$out" || echo "::warning::preflight-skills: Copilot mentions factory-only asset '$n' (may be a model slip; files are absent)"
done
echo "preflight-skills: live discovery ok: agents ${agents[*]}; skills ${skills[*]}"
rm -f "$out"
