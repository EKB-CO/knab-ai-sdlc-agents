# Linking the upstream `appian-spring` slice

1. **Check the upstream slice**: `.conversion/<upstream>/run.json` is complete: `conv-state.mjs next` on it prints
   `done`. Not complete: do discovery and the manifest, then set `scaffold` `blocked` with reason `upstream-incomplete`.
2. **Get the OpenAPI document** of the converted Spring app: run the jar on the scratch database and fetch
   `/v3/api-docs` when springdoc is part of the slice, otherwise derive the document from the controllers of the
   upstream slice (method, path, inputs, response shapes) and say it is derived. Save it as
   `.conversion/<this slice>/upstream/openapi.json`, with the endpoint map (Appian web API path to Java path) next to it.
3. **Generate the typed client** into the Angular target (decision `api.client-generator`), keep it in a folder the
   converter may import (for example `src/app/api/`) and never edit generated files by hand.
4. **Endpoint set**: list every method and path template in the OpenAPI as `upstream/endpoints.json`. This is the only set
   the converted app may call.
5. **Verification**: record the converted app's API calls (the fixture of `<skill>/sources/react/assets/fixtures.mjs` works
   for any Playwright suite) and run
   `node <skill>/scripts/contract-diff.mjs openapi-subset .conversion/<slice>/upstream/openapi.json <call logs>`.
   Any call outside the OpenAPI is a finding routed to the unit whose code makes it.
6. **Task API**: task forms use the Java task endpoints (list by candidate group, get with variables, claim, complete) from
   the same document; the role checks must match the group mapping of the upstream security unit.
