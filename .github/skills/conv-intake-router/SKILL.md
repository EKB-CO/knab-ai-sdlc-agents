---
name: conv-intake-router
description: Intake for a conversion slice. Classify the source (React, Node API, ASP.NET Core, Appian export), split mixed packages into slices, order slices, confirm scope and profile with the user, and create .conversion/<slice>/run.json. Use when no slice exists yet or the user asks which conversion applies.
---

# Intake and routing

Stage `intake`. Output: `.conversion/<slice>/run.json`, `intake.md`, and `conversion.profile.yaml` in the consumer
repo if it has none. Read-only on the source. Ask at most the questions below, with a proposed default each.

1. **Ask for the chunk.** Repository, app folder, and what part: a route group, controller group, service, or set of
   Appian objects. Small is the point: prefer one route group, one resource, one service. If the user names the
   whole application, propose a first slice with the fewest dependencies and the clearest oracle.
2. **Classify** with [detection](references/detection.md). Look only at manifests, entry points and folder layout.
   The result is one `kind` per slice: `react-angular`, `node-spring`, `dotnet-spring`, `appian-spring`,
   `appian-angular`. A source of another kind (Java, Vue, Python) is not supported: say so and stop.
3. **Split mixed sources.** One package with React and a server is two slices (`client` and `server` paths) with
   the same repo root. When the two cannot be told apart, ask which paths to use; never collapse both onto `.`.
   An Appian export is two slices: `appian-spring` first, then `appian-angular`, which names the first as
   `upstream`. MCP or a browser without an export is a question, not a reason to refuse other slices.
4. **Order slices.** Backend before frontend when both are in play: the frontend then calls the converted API.
   `appian-spring` before `appian-angular`. A `dotnet-spring` slice that called Appian web APIs waits for the
   `appian-spring` endpoint map. Independent slices can run in parallel sessions.
5. **Name and confirm.** Slice id: lowercase kebab, for example `storefront-cart`. Create the target path from the
   profile `output_dir_template`. Propose profile values that the code does not decide (package root, or for the Libra scaffold `domain`,
   `service_type` and `include`; Angular
   major, Tailwind versus original styles through `quality.parity`). A person confirms them; record answers and
   open questions in `intake.md`.
6. **Create state.** `node <conv-workflow>/scripts/conv-state.mjs init .conversion/<slice> --kind <kind> --slice <id>`
   then fill `source`, `target` and `upstream` in `run.json`. Copy
   `<conv-workflow>/templates/conversion.profile.yaml` to the repo root if absent. Propose branch `conv/<slice>`;
   create it only if the user agrees.
7. Mark `intake` `passed` and name the next stage (`prerequisites`). Stop.

Never start a conversion of a slice whose kind you could not classify with evidence. Never merge two apps into one
slice to save time.
