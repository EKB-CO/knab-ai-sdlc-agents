# Loading and measurement

Adapted from the user-provided context skill. Its fa-specific budgets, tool
discovery, caching and compaction claims are not portable native Copilot facts.

## Intended sequence

Small baseline and skill metadata -> selected skill instructions -> needed
references/templates/scripts and project artifacts. Do not read every skill,
use library-wide `@` includes, or recursively load references at startup.
Native `.github/skills/<name>/SKILL.md` placement matters; a sibling checkout or
`InstructionProcessor` prompt-file embedding is not native discovery.

Required stages request an installed skill by name through a verified supported
mechanism. Optional selection uses relevant descriptions. Listing a skill is
not invocation. Missing capabilities/dependencies must fail/block explicitly,
not fall back to prompt stuffing or broad permissions.

## Provider evidence

Record actual cwd, code/input/payload revisions, runtime/pack/CLI/model identity,
required names, permissions and signal provenance. Verify the real headless
dmtools/provider route, not only standalone Copilot. Use controlled unique fixture
content plus supported invocation/file-read events. Model self-report alone
does not prove selection or lazy reads. Unsupported observations are unavailable.

## Consumption

Prompt bytes/characters are not measured tokens. Track supported input/output,
cache components, request/retry counts and duration with known semantics.
Do not double-count cache reads or assume cache savings reduce context occupancy.
Native Copilot subscription/premium-request accounting is not generic API pricing.

Keep stable content ordered consistently where the provider supports caching,
but do not claim cache hits without observed evidence. Never transfer fa token
ledger semantics, cache-control flags, compaction limits or memory paths blindly.
Do not silently truncate required/security context to meet a guessed budget.

Match versions/model/input and task outcomes for eager-versus-native comparisons.
Use small targeted procedures, bounded artifacts and relevant retrieval rather
than prefetching whole repositories/ticket trees. Persist handoff facts and
decisions outside chat; do not assume another agent inherits context.
