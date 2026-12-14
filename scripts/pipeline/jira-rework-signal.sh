#!/usr/bin/env bash
# Moves a ticket to "In Rework" when its PR fails CI or conflicts with main
# (used by .github/workflows/knab-jira-rework-signal.yml).
#
#   ci-failed     CI failed on a PR (env PR_NUMBER or HEAD_SHA)
#   conflicts     every open PR that conflicts with main
#
# The Jira SM pack has a rule "In Rework -> pr_rework" but nothing that notices a
# red CI run or a merge conflict, so this fills that one gap. It only moves the
# ticket; the SM's rework rule (jira-sm.json) starts copilot-rework, once, guarded by its
# skip label. A ticket is moved only while it is in the review status, once per PR
# head, and at most MAX_ATTEMPTS times per PR.
#
# Env: REPO, GH_TOKEN, JIRA_BASE_PATH, JIRA_EMAIL, JIRA_API_TOKEN;
#      JIRA_PROJECT_KEY (required), optional MAX_ATTEMPTS (3), BASE_BRANCH (main),
#      DMTOOLS_CONFIG (./.dmtools/config.js).
# Status names come from .dmtools/config.js (jira.statuses), like the agents.
set -euo pipefail

: "${REPO:?}" "${JIRA_BASE_PATH:?}" "${JIRA_EMAIL:?}" "${JIRA_API_TOKEN:?}"
PROJECT="${JIRA_PROJECT_KEY:?}"
BASE_BRANCH="${BASE_BRANCH:-main}"
export DMTOOLS_CONFIG="${DMTOOLS_CONFIG:-./.dmtools/config.js}"
MAX_ATTEMPTS="${MAX_ATTEMPTS:-3}"
BASE="${JIRA_BASE_PATH%/}"
AUTH="${JIRA_EMAIL}:${JIRA_API_TOKEN}"

lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

cfg_status() {
  node -e "const c=require(require('path').resolve(process.env.DMTOOLS_CONFIG));const s=(c.jira&&c.jira.statuses)||{};console.log(s[process.argv[1]]||process.argv[2])" \
    "$1" "$2" 2>/dev/null || printf '%s\n' "$2"
}
STATUS_REVIEW="$(cfg_status IN_REVIEW 'In Review')"
STATUS_REWORK="$(cfg_status IN_REWORK 'In Rework')"

# Evaluate a JS expression over JSON on stdin (j = parsed input, T = $T).
json() {
  node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{const j=JSON.parse(s);const T=process.env.T||"";const v=(new Function("j","T","return ("+process.argv[1]+")"))(j,T);process.stdout.write(v==null?"":String(v))})' "$1"
}

jira_status() {
  curl -fsS -u "$AUTH" "${BASE}/rest/api/3/issue/$1?fields=status" | json 'j.fields.status.name'
}

# Move the ticket to a status (matched by transition name or target status).
jira_move() {
  local key="$1" target="$2" id
  id="$(curl -fsS -u "$AUTH" "${BASE}/rest/api/3/issue/${key}/transitions" \
    | T="$(lower "$target")" json '(j.transitions.find(t=>t.name.toLowerCase()===T||t.to.name.toLowerCase()===T)||{}).id')"
  if [ -z "$id" ]; then
    echo "::error::No transition to '${target}' for ${key}."
    return 1
  fi
  curl -fsS -u "$AUTH" -X POST -H 'Content-Type: application/json' \
    -d "{\"transition\":{\"id\":\"${id}\"}}" "${BASE}/rest/api/3/issue/${key}/transitions" >/dev/null
}

rework_request() {
  local pr="$1" reason="$2" state ref title body sha key current markers attempts
  state="$(gh pr view "$pr" --repo "$REPO" --json state,isCrossRepository,isDraft --jq '[.state,.isCrossRepository,.isDraft]|@tsv')"
  if [ "$state" != "$(printf 'OPEN\tfalse\tfalse')" ]; then
    echo "PR #${pr}: not an open, non-draft, same-repo PR (${state//$'\t'/ }); skipping."
    return 0
  fi
  ref="$(gh pr view "$pr" --repo "$REPO" --json headRefName --jq .headRefName)"
  title="$(gh pr view "$pr" --repo "$REPO" --json title --jq .title)"
  body="$(gh pr view "$pr" --repo "$REPO" --json body --jq .body)"
  sha="$(gh pr view "$pr" --repo "$REPO" --json headRefOid --jq .headRefOid)"
  key="$(printf '%s %s %s' "$ref" "$title" "$body" | grep -oE "${PROJECT}-[0-9]+" | head -1 || true)"
  if [ -z "$key" ]; then
    echo "PR #${pr}: no ${PROJECT} ticket key; leaving it to its author."
    return 0
  fi
  current="$(jira_status "$key")"
  if [ "$(lower "$current")" != "$(lower "$STATUS_REVIEW")" ]; then
    echo "PR #${pr}: ${key} is '${current}', not '${STATUS_REVIEW}'; no rework request."
    return 0
  fi
  markers="$(gh api "repos/${REPO}/issues/${pr}/comments" --paginate \
    --jq '.[] | select(.body | startswith("<!-- jira-rework-signal")) | .body | split("\n")[0]' || true)"
  if printf '%s\n' "$markers" | grep -q "head=${sha}"; then
    echo "PR #${pr}: rework already requested for head ${sha:0:9}; waiting."
    return 0
  fi
  attempts="$(printf '%s\n' "$markers" | grep -c '<!-- jira-rework-signal' || true)"
  if [ "$attempts" -ge "$MAX_ATTEMPTS" ]; then
    echo "::warning::PR #${pr} still needs rework after ${attempts} requests; leaving it for a human."
    return 0
  fi
  jira_move "$key" "$STATUS_REWORK"
  echo "Moved ${key}: '${current}' -> '${STATUS_REWORK}' (${reason})."
  gh pr comment "$pr" --repo "$REPO" --body "<!-- jira-rework-signal head=${sha} reason=${reason} -->
${key} moved to ${STATUS_REWORK}: ${reason}. The Jira SM will start the rework agent (request $((attempts + 1)) of ${MAX_ATTEMPTS})."
}

cmd_ci_failed() {
  local pr="${PR_NUMBER:-}"
  if [ -z "$pr" ] && [ -n "${HEAD_SHA:-}" ]; then
    pr="$(gh api "repos/${REPO}/commits/${HEAD_SHA}/pulls" --jq '.[0].number // empty')"
  fi
  if [ -z "$pr" ]; then
    echo "::notice::No open PR for this CI run; nothing to do."
    return 0
  fi
  rework_request "$pr" "CI failed"
}

cmd_conflicts() {
  local prs pr
  prs="$(gh pr list --repo "$REPO" --state open --base "$BASE_BRANCH" \
    --json number,isDraft,isCrossRepository,mergeable \
    --jq '.[] | select(.isDraft == false and .isCrossRepository == false and .mergeable == "CONFLICTING") | .number')"
  if [ -z "$prs" ]; then
    echo "No conflicting PRs."
    return 0
  fi
  for pr in $prs; do
    rework_request "$pr" "merge conflict with ${BASE_BRANCH}"
  done
}

case "${1:-}" in
  ci-failed) cmd_ci_failed ;;
  conflicts) cmd_conflicts ;;
  *) echo "usage: $0 ci-failed | conflicts" >&2; exit 2 ;;
esac
