# Semantic parity checklist

Build a feature-to-source-to-test matrix before porting. Expected behaviour comes
from observed contracts and approved requirements, not the worker's preferences.
Use sanitized fixtures and isolated dependencies; never run,
build or test the .NET source. Observed behaviour comes from recordings the consumer
supplies; otherwise derive the expected result from the code with file and line, and
say in the parity report that it was derived, not observed.

| Boundary | Evidence to preserve |
|---|---|
| HTTP and validation | Routes, binding, status codes, headers, error messages and payload shapes; authentication/authorization policy and middleware order |
| Numbers | Decimal scale and rounding, overflow, integer division and unsigned ranges; use deliberate `BigDecimal` construction and comparisons |
| Time | UTC/local assumptions, offsets, daylight-saving transitions and precision; choose instant versus calendar-local semantics explicitly |
| Missing values | Null versus absent versus default; empty collections and nullable primitives; serialization names and enum representations |
| Persistence | Transaction boundaries, isolation, query ordering, lazy loading, tracking, retries and side effects; preserve schemas unless approved |
| Async and lifetime | Cancellation, timeout/retry semantics, exception propagation, request-scoped dependencies, concurrency and idempotency |
| Platforms | Windows-specific APIs, COM, desktop UI, WCF and unsupported protocols require a decision, not a guessed direct replacement |

Spring MVC/Security, Jackson, JPA/JDBC and JUnit are candidates, not automatic
equivalents. Keep useful existing SQL and explicit behaviour. Do not introduce
microservices, cloud migration, new databases or IaC tools without scope approval.
Compare the Java target with contract tests, golden fixtures from supplied recordings
or replay in an isolated environment. Coverage alone does not demonstrate equivalence.

For each deviation record source evidence, target behaviour, affected features,
tests, rationale and human decision. Missing parity evidence blocks handover.
