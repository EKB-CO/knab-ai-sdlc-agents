# Local execution safety

Design, verification and automation work offline. Execution requires explicit
human authorization for the exact non-production environment, build, actions,
test roles, synthetic fixtures, stubbed dependencies and cleanup. Read-only BA
Appian Dev MCP access is unchanged. Use UI first; any execution MCP adapter is
separate, off by default and requires explicit client approval. Never discover
or execute arbitrary operations. Select one app and one system per run.

QA authentication material stays outside the repository and reports. Don't use
real customer data. Default to no traces, screenshots or video: enable evidence
capture only when the environment and artifacts are safe to capture, and check
for PII, tokens and sensitive URLs before sharing. Allure raw results and runner
output remain private. Report safe aliases and sanitized references, never
error payloads or browser state. Stop if preconditions fail or side effects
exceed the authorized scope.
