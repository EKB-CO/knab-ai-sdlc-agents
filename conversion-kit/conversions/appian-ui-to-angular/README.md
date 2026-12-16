# Appian UI to Angular

Converts the UI of an Appian application (sites, pages, SAIL interfaces, record views, task forms) to Angular
standalone components that call only the converted Spring API. Kind `appian-angular`, skill `conv-appian-ui-to-angular`,
target `conv-target-angular`. For the Knab Appian Style Library workflow of the `knab-ai-sdlc-agents` library
(`appian-interface-converter`) see its own guide; this kit follows the factory's workflow with oracle and gates.

## Prerequisites

- An approved `appian-spring` slice for the same application (its OpenAPI is the only API the app may call).
- The Appian export; optional screen recordings under `recordings/screens/`; optional user-provided sign-in for
  evidence from a non-production site (credentials only in your environment).

## Example

```text
Use conv-lead to start a conversion slice: the KYC site pages and the review task form of export/ (Appian UI) to Angular.
The upstream slice is kyc-logic. Run one stage at a time and stop at every gate. Do not commit or push.
```

The decisions gate will ask for the component library and the group-to-route-guard mapping.

## What you get

`apps/<app>-angular/` with a route table from the site structure, one component per interface and task form, a typed API
client from the upstream OpenAPI, guards from the groups, and the evidence that no call leaves the OpenAPI.

## Limits

Appian is not started, so the oracle is a manifest derived from the inventory and the SAIL (`stability: assumed`) unless you
provide live evidence. Visual parity with Appian is not measured; screen recordings are references for a reviewer.
