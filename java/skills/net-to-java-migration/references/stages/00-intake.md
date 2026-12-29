# Stage 00: Intake (technical-lead; awaiting-approval)

Template: [00-intake](../../templates/artifacts/00-intake.md). Output: `00-intake/intake.md` and a reviewed `migration.config.json`.

1. Confirm the source path exists and list solutions/projects, target frameworks and rough size. Read-only; do not build.
2. Gather decisions, proposing a default for each so a human can confirm: scope (in/out); Java version and framework (proposals: 21 / Spring Boot); packaging; build tool (Gradle Wrapper); **approved CRAP measurement** (or record it as missing); architecture mode `mirror` (default) or `custom` with constraints; whether optional stage 03 is enabled (enable if the source lacks documentation); infrastructure (platform, IaC, CI, environments, data stores); non-functional needs; whether recordings of the .NET app (HAR, sample responses, SQL results) can be supplied, because it is never run here, and whether test data exists; existing tests/docs; approval gates.
3. Record decisions in intake.md and propose matching `migration.config.json` changes (humans approve config changes): `architecture.mode`/`constraints`, `quality.format` (`tool`, `style`), and `quality.crap` (`tool`, `version`) once a Gradle-compatible measurement is approved. If none is approved, leave `quality.crap` out and record it as a blocker for stage 09.
4. End `awaiting-approval` with the assumptions listed. Do not read code in depth (stage 01) and do not design (stage 04).

Exit: every template field is filled or marked `unknown` with an owner; a human approves.
