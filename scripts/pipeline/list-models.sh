#!/usr/bin/env bash
# Lists the models the Copilot API offers for COPILOT_GITHUB_TOKEN and flags COPILOT_MODEL.
# Best-effort and read-only (no model call); never fails the job.
set -uo pipefail
want="${COPILOT_MODEL:-}"
echo "list-models: configured=${want:-<none>}"
[ -n "${COPILOT_GITHUB_TOKEN:-}" ] || { echo "(COPILOT_GITHUB_TOKEN not set)"; exit 0; }
body="$(curl -fsS --max-time 30 -H "Authorization: Bearer $COPILOT_GITHUB_TOKEN" -H "Copilot-Integration-Id: copilot-developer-cli" https://api.githubcopilot.com/models 2>&1)" \
  || { echo "(models API not reachable with this token: $(echo "$body" | head -c 160))"; exit 0; }
ids="$(printf '%s' "$body" | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{try{const j=JSON.parse(s);(j.data||j).forEach(m=>console.log(m.id||m))}catch(e){}})' | sort -u)"
found=false
while IFS= read -r id; do
  [ -n "$id" ] || continue
  if [ "$id" = "$want" ]; then echo "  * $id   <-- configured"; found=true; else echo "  - $id"; fi
done <<< "$ids"
[ -z "$want" ] || [ "$found" = true ] || echo "::warning::configured model '$want' is not in the list above"
exit 0
