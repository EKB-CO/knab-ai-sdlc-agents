---
name: conv-intake-router
description: Intake for a conversion slice. Classify the source (React, Node API, ASP.NET Core, Appian export), split mixed packages into slices, order slices, choose conventional defaults, and create .conversion/<slice>/run.json. Use when no slice exists yet or the user asks which conversion applies.
---

# Intake and routing

Stage `intake`. Output: `.conversion/<slice>/run.json`, `intake.md`, and `conversion.profile.yaml` in the consumer
repo if it has none. Read-only on the source. Choose conventional defaults for reversible intake/profile choices and
continue to `prerequisites`; stop only for ambiguous scope, unsupported source kind, conflicting target paths, missing
required values that have no safe convention, credentials, destructive actions or external side effects.

1. **Ask for the chunk.** Repository, app folder, and what part: a route group, controller group, service, or set of
   Appian objects. Small is the point: prefer one route group, one resource, one service. If the user names the
   whole application, propose a first slice with the fewest dependencies and the clearest oracle.
2. **Classify** with [detection](references/detection.md). Look only at manifests, entry points and folder layout.
   The result is one `kind` per slice: `react-angular`, `node-spring`, `dotnet-spring`, `appian-spring`,
   `appian-angular`. A source of another kind (Java, Vue, Python) is not supported: record the evidence and stop.
3. **Split mixed sources.** One package with React and a server is two slices (`client` and `server` paths) with
   the same repo root. When the two cannot be told apart, choose the smallest evidenced server/backend slice first;
   never collapse both onto `.`. An Appian export is two slices: `appian-spring` first, then `appian-angular`, which
   names the first as `upstream`. MCP or a browser without an export is recorded as a missing source for that slice,
   not a reason to refuse other slices.
4. **Order slices.** Backend before frontend when both are in play: the frontend then calls the converted API.
   `appian-spring` before `appian-angular`. A `dotnet-spring` slice that called Appian web APIs waits for the
   `appian-spring` endpoint map. Independent slices can run in parallel sessions.
5. **Name and default.** Slice id: lowercase kebab, for example `storefront-cart`. Create the target path from the
   profile `output_dir_template`. Propose profile values that the code does not decide (package root, Angular
   major, Tailwind versus original styles through `quality.parity`). Use the proposed default without asking when
   the value is high-confidence, conventional or reversible, and record it as an automatic default in `intake.md`.
   For Spring targets, default `package_root` without asking: prefer an existing Java base package if present,
   otherwise use `com.example.<app>` where `<app>` is the normalized slice/app name.
6. **Create state.** `node <conv-workflow>/scripts/conv-state.mjs init .conversion/<slice> --kind <kind> --slice <id>`
   then fill `source`, `target` and `upstream` in `run.json`. Copy
   `<conv-workflow>/templates/conversion.profile.yaml` to the repo root if absent. Record branch `conv/<slice>`, but
   do not create or switch branches unless git side effects were explicitly authorized in the current prompt.
7. Mark `intake` `passed` and immediately return to `conv-workflow`, run `conv-state.mjs sequence
   .conversion/<slice>`, and continue with `prerequisites` if no blocker remains.

Never start a conversion of a slice whose kind you could not classify with evidence. Never merge two apps into one
slice to save time.
