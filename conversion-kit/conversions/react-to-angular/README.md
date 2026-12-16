# React to Angular

Converts a chunk of a React client (a route group with its components, hooks, stores and API services) to Angular
standalone components with signals. Kind `react-angular`, skill `conv-react-to-angular`, target `conv-target-angular`.

## Prerequisites

- Node and the app's package manager; registry tokens exported as environment variables when the app needs them.
- A way to run the original: its own backend, or a scratch database from `conversion-kit/docker/compose.scratch.yaml`. The original
  must render; if it does not, the oracle stage stops and says so.
- Playwright with Chromium (installed in the kit's container image).
- Optional: a converted `node-spring` slice for the app's API (convert the backend first).

## Example

```text
Use conv-lead to start a conversion slice: the cart and checkout routes of apps/storefront (React) to Angular.
Strict visual parity. Run one stage at a time and stop at every gate. Do not commit or push.
```

Then, per session, `Use conv-lead to continue slice storefront-cart`. At the oracle gate, open
`.conversion/storefront-cart/gates/oracle.md`, read the flows, screenshots and network contract, and set
`status: approved` or `changes-requested` with a comment.

## What you get

`apps/storefront-angular/` (the target app) on branch `conv/storefront-cart`, plus under `.conversion/storefront-cart/`:
inventory, the approved browser suite, decisions, plan with acceptance criteria, units status, verification evidence,
coverage, review findings and a report. The original tree is unchanged.

## Limits

Behaviour is proven only for what the suite covers (suite floor gaps are listed). Server-rendered frameworks (Next.js,
Remix) are flagged and may need a different approach. Server files in the tree are handed off, not converted. Visual
parity is judged per screenshot band (99, 95, 90 percent matching pixels).
