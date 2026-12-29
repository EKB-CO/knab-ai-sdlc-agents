# Recording the contract of an original you cannot start

Used by `dotnet-spring` and `appian-spring` slices when the original runs in an environment you only reach over the
network (a non-production Appian site, a shared .NET service) or when you only have recordings. Two sources, usable
together. A .NET original is never started here; what no recording covers is derived from its code
(`<spring>/sources/dotnet/oracle.md`). Mark each .NET exchange with its `evidence` ([contract-compare](contract-compare.md)).

## Configuration: `.conversion/<slice>/external.yaml`

Template: `<spring>/sources/dotnet/external.yaml` and `<spring>/sources/appian-logic/external.yaml`. Fields:

- `base_url`: non-production URL (never production).
- `headers`: values may reference `${NAME}`; expanded from the environment at use time. A missing variable is an
  error that names it; never send an empty value, never write the expanded value to a file.
- `recordings`: HAR files, relative to the repository.
- `allow_writes`: routes (`POST /suite/webapi/kyc/reviews`) that may be called live. Everything else is read-only.
- `samples`: a real value per path parameter; `bodies`: request body per route; `volatile`: JSON paths per route.
- `seed_sql`: SQL loaded into the scratch database before the converted app runs.
- `upstream`: the completed local slice this one builds on (see `run.json`).

## From a HAR file

1. Keep entries whose URL is under the API base path; drop static assets and tracking.
2. Each entry becomes an exchange (`id` from method and path, in recorded order): request method, path, query, body;
   response status, media type, headers, body.
3. Replace credentials: `Authorization`, `Cookie`, `Proxy-Authorization`, `Set-Cookie`, and any header or body field
   whose name looks like api key, token, secret or password becomes `${REDACTED}`. The converted app is given its own
   probe credential when replayed; never compare credential values.
4. Several entries for the same request in one HAR: compare them to find volatile fields.

## Live recording

1. Build probes from the inventory's endpoints: path parameters from `samples` (or a clearly missing id such as
   `999999` for the not-found case), bodies from `bodies` or generated from the declared inputs with **unique** values.
2. Send reads freely; send a write only if its route is in `allow_writes` (remote data cannot be reset between probes,
   so writes are opt-in and carry unique values).
3. Record twice, in the same order; fields that differ between the two recordings are volatile
   (`contract-diff.mjs volatile`). Without a second recording, mark likely volatile fields from the declaration
   (timestamps, generated ids) and say they are unverified.
4. Stop and block when a probe would change real data you cannot undo.

## Limits to state at the gate

What the recording does not cover (routes never called, error answers not provoked), whether it is a HAR or live, the
environment name, and that the remote system state may have changed between recordings.
