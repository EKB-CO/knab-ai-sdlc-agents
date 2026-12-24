---
applyTo: ".github/agents/**,.github/skills/**,java/agents/**,java/skills/**"
---

Keep agent definitions lean and skill names unique. Native skills load on demand;
do not duplicate their bodies in agents or task prompts. Preserve bundled relative
references and project-owned files. No custom profile parser is required.

The factory specialist is local-interactive only. dmtools runs only on approved
headless CI workers. Default to Dart; use Java only when explicitly selected.
Do not add credentials, live dispatch, publication or deployment as implicit
setup steps. Verify runtime-specific behavior and state unverified claims.
