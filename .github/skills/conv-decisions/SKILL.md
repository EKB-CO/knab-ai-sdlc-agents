---
name: conv-decisions
description: Decide how each source dependency or capability is recreated in the target (built-in, own code or a package) with a reproducible score, registry facts, policy, precedent and team replacements, record it, and turn uncertain choices into local defaults or blockers. Use for the decide stage of any conversion slice.
---

# Dependency decisions

Stage `decide`. For every capability the discovery inventory found (keys like `forms.management`,
`be.validation`, `bpm.engine`), produce one decision record in `.conversion/<slice>/decisions.md`. The score is
computed by the rubric, not by taste; a model's job here is gathering facts and writing the rationale.

1. **List capabilities** from `inventory.json` using the kind skill's `references/capabilities.md` (catalog of
   options per capability). Capabilities of the other side (`be.*` in a frontend slice, or packages in
   `handoff.json`) are `delegated`: record them, do not decide them.
2. **Apply team replacements first.** `conversion.profile.yaml` or the user's instructions may pin a source
   package to a target (`builtin`, `own_code` or `package`, with version and registry). Validate before pinning:
   the package exists in its registry, the version fits the target (Angular major peer range, Spring Boot 3 and
   Java 21), the licence and advisories pass the policy, and no recorded precedent contradicts it. Any failure
   escalates the decision with the replacement preselected and the reasons. A private registry token is read from the
   environment (`NPM_TOKEN_<HOST>`, `MAVEN_TOKEN_<HOST>`), never from a file.
3. **Gather facts for package options** with the project's tools or public registries: `npm view <pkg> --json`,
   OSV advisories, Maven Central search, deps.dev. No network: mark the facts `incomplete data` and escalate.
   Never invent download counts, dates or licences.
4. **Score** each option with [scoring](references/scoring.md) and the profile weights. Add flags for advisories,
   archived or deprecated packages, licence needing review, incomplete data.
5. **Choose.** Precedent first (a recorded earlier decision for the same capability), then the policy's preferred
   option, then the highest score. Record a local risk when the top two are within `escalation_margin` (0.03), when
   any flag applies, when the catalog marks the capability `review: always`, when there are no options, or when the
   capability is unknown. Unknown capability: propose two to four options (`builtin`, `own_code`, `package`),
   verifying that every package exists; none verifiable means block only when no built-in or own-code fallback is
   safe.
6. **Record** each decision with [the template](templates/decision-record.md). Pinned packages are listed for the
   scaffold stage (`decisions.md` section "Pinned packages": name, version, registry).
7. **Checkpoint.** If anything has local risk, set `gates.decisions.required` to `true` in `run.json`, write
   `gates/decisions.md` (each risk with options, scores, flags and the automatic local default) as `recorded`, and
   continue. Otherwise set the gate `required: false` and mark `decide` `passed`.

Human decisions are precedent with the highest weight. Keep project precedent in
`.conversion/decisions-precedent.md` (recorded precedent decisions only, one line each); read it first. Automatic local
decisions for this slice do not bind other slices unless a person later adds them to the precedent file.
