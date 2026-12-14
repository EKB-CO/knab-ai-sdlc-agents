#!/usr/bin/env bash
# Resolve a runtime version to a concrete value and print it.
#
#   resolve-version.sh NAME VALUE
#
# NAME  dmtools | copilot | agents
# VALUE a pinned version/tag, or the word "latest" (explicit opt-in; resolved once, then printed).
# An empty VALUE is an error: unattended runs must not float by accident.
# Env for "latest": GH_TOKEN (dmtools, agents), network access (copilot via npm).
set -euo pipefail
name="${1:?usage: resolve-version.sh dmtools|copilot|agents VALUE}"
value="${2:-}"
[ -n "$value" ] || { echo "resolve-version: no $name version given; pin one (or pass 'latest' explicitly)" >&2; exit 1; }
if [ "$value" != "latest" ]; then printf '%s\n' "$value"; exit 0; fi
case "$name" in
  dmtools) gh release view --repo epam/dmtools-dart --json tagName --jq .tagName ;;
  agents)  gh api repos/IstiN/dmtools-agents/releases/latest --jq .tag_name ;;
  copilot) npm view @github/copilot version ;;
  *) echo "resolve-version: unknown name '$name'" >&2; exit 2 ;;
esac
