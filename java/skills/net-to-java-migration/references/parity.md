# Semantic parity checklist

Build a feature-to-source-to-test matrix before porting. Expected behaviour comes
from observed contracts and approved requirements, not the worker's preferences.
Use sanitized fixtures and isolated dependencies; do not execute the source
against production systems. A source build/run requires explicit consumer
permission and writes to isolated scratch directories, never the protected tree.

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
Compare source and target using contract tests, golden fixtures or replay in an
isolated environment. Coverage alone does not demonstrate equivalence.

For each deviation record source evidence, target behaviour, affected features,
tests, rationale and human decision. Missing parity evidence blocks handover.
