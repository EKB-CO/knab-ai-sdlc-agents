#!/usr/bin/env bash
# Configure the Copilot backend for a headless leg: model selection + token, exported to $GITHUB_ENV.
#
# Env: COPILOT_TOKEN        fine-grained token for the Copilot CLI (secret COPILOT_GITHUB_TOKEN), required
#      CONFIG_FILE          runner JSON; params.envVariables.AGENT_MODEL wins when present
#      COPILOT_MODEL_VAR    repository variable COPILOT_MODEL, used when the runner has no AGENT_MODEL
# Never prints the token; masks it for the Actions log.
set -euo pipefail
: "${COPILOT_TOKEN:?AI backend needs the COPILOT_GITHUB_TOKEN secret}"
model=""
if [ -n "${CONFIG_FILE:-}" ] && [ -f "$CONFIG_FILE" ]; then
  model="$(node -e 'try{const c=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));process.stdout.write(String((c.params&&c.params.envVariables&&c.params.envVariables.AGENT_MODEL)||""))}catch(e){}' "$CONFIG_FILE" || true)"
fi
[ -n "$model" ] || model="${COPILOT_MODEL_VAR:-}"
[ -n "$model" ] || { echo "configure-copilot: set AGENT_MODEL in the runner JSON or the COPILOT_MODEL repository variable" >&2; exit 1; }
echo "::add-mask::${COPILOT_TOKEN}"
: "${GITHUB_ENV:?must run inside GitHub Actions}"
{ echo "COPILOT_GITHUB_TOKEN=${COPILOT_TOKEN}"; echo "COPILOT_MODEL=${model}"; } >> "$GITHUB_ENV"
echo "AI backend: copilot, model: ${model}"
