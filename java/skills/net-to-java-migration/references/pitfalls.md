# Semantic pitfalls when porting C# to Java

Each item has caused silent behaviour change. Check them when porting a feature and add a test where the feature is affected.

## Numbers
- **Unsigned integers** (`uint`, `ulong`, `byte`): Java has none (`byte` is signed). Use a wider type or `Integer.toUnsignedLong` and friends.
- **Overflow:** C# is unchecked by default, throws only in `checked` blocks; Java wraps silently, and `Math.addExact` throws. Match the original.
- **Integer division and modulo with negatives** behave the same (truncate toward zero), but `Math.floorMod` differs from `%`.
- **`decimal` to `BigDecimal`:** specify scale and `RoundingMode`. .NET `Math.Round` defaults to banker's rounding (`MidpointRounding.ToEven`); `BigDecimal.setScale(n, HALF_UP)` does not. Use `HALF_EVEN` to match the default. Compare with `compareTo`, not `equals` (scale matters).
- **`float`/`double` formatting and parsing** differ by culture and by algorithm; round-trip tests are needed.

## Strings and culture
- `string.ToUpper()`, `ToLower()`, `Compare`, `StartsWith`, `IndexOf` use the current culture in .NET; Java `String` methods are locale-dependent for case conversion only. Choose explicitly: `Locale.ROOT` for invariant, or the same culture as .NET.
- `string.Equals` is ordinal; `string.Compare` is culture-aware. Java `equals` is ordinal, `compareTo` is by UTF-16 code unit.
- `string.Format`/interpolation with culture-specific numbers and dates: replicate with `String.format(Locale, …)` or `DateTimeFormatter` with the same locale and pattern.
- `string.Split`, `Trim`, `Substring` edge cases differ (`Split` retains empty entries by default in .NET, Java `split` drops trailing empties). Java `strip` vs `trim` treat whitespace differently.
- .NET strings are UTF-16 like Java; file and stream default encodings differ. Always set UTF-8 explicitly unless the source used another.

## Dates and times
- `DateTime` has a `Kind` (Utc, Local, Unspecified) and no zone; map to `Instant`, `LocalDateTime` or `ZonedDateTime` depending on how it is used. Do not default to `LocalDateTime`.
- `DateTime.Now` depends on server zone; inject a `Clock` and match the zone configuration.
- `DateTimeOffset` maps to `OffsetDateTime`. `TimeSpan` maps to `Duration` (not `Period`).
- Day of week numbering, week-of-year rules and first day of week are culture-dependent in both platforms.
- Database `datetime`/`datetime2`/`datetimeoffset` mapping to JDBC types must be explicit.

## Collections and ordering
- `Dictionary<K,V>` iteration order is insertion-like in practice but not guaranteed; `HashMap` is unordered. Use `LinkedHashMap` where the source order is observable, or sort explicitly.
- `List.Sort` is unstable; LINQ `OrderBy` is stable; Java `List.sort` and `Collections.sort` are stable.
- `SortedDictionary`/`SortedSet` comparer defaults differ for strings (culture vs code unit).
- Mutating a collection during enumeration throws in both, with different exception types.

## LINQ vs Streams
- LINQ is lazy and re-enumerable; a Java `Stream` is single-use. Materialise to a list when the source enumerates twice.
- LINQ `First`/`Single` throw on empty or multiple; map to `findFirst().orElseThrow(...)` with the matching exception.
- `Where` after `ToList` vs before changes where evaluation happens; keep the same order of operations.
- `GroupBy` preserves first-seen group order; `Collectors.groupingBy` uses a `HashMap` unless you supply `LinkedHashMap`.
- `IQueryable` pushes evaluation to the database; do not stream over a materialised table.

## Equality and value semantics
- `struct`s and `record`s have value equality by default; Java classes use reference equality unless `equals`/`hashCode` are defined. Java `record` gives value equality; mutable arrays inside do not.
- `==` on strings in C# compares value; in Java it compares reference.
- Struct copy-on-assign has no Java analogue; make types immutable to avoid aliasing bugs.

## Null handling
- Nullable reference types are compile-time hints in C#. Java has no compile-time null safety by default; add validation at boundaries where C# relied on it.
- `?.`, `??`, `??=` have no direct operators; use `Optional`, ternaries or explicit checks.
- `int?` arithmetic with null yields null in C#; Java unboxing throws `NullPointerException`.

## Concurrency and async
- `async`/`await` resumes on a synchronization context; `CompletableFuture` runs on pools. Deadlock and ordering behaviours differ. Decide the model once (blocking with virtual threads is the simplest) and record it in an ADR.
- `lock`, `Monitor`, `SemaphoreSlim`, `ConcurrentDictionary` map to `synchronized`/`ReentrantLock`, `Semaphore`, `ConcurrentHashMap`; compound operations (`GetOrAdd`) need `computeIfAbsent` and care about side effects in the lambda.
- Cancellation (`CancellationToken`) has no direct equivalent; use interruption, a flag, or the framework's timeout support.
- Fire-and-forget tasks swallow exceptions differently; make failure behaviour explicit.

## Exceptions
- C# has no checked exceptions. Keep Java exceptions unchecked for domain errors.
- Exception messages and types may be asserted by tests or exposed by APIs; keep text and mapping to HTTP status codes identical.
- `finally` and `using` semantics match, but suppressed exceptions are added in Java try-with-resources.

## Serialization
- `System.Text.Json` defaults: camelCase properties, case-insensitive reads (when configured), omits nothing by default, enums as numbers. Jackson defaults: property names as declared, case-sensitive, fail on unknown properties unless configured (Spring Boot disables that by default), enums as names. Configure Jackson to match the real wire format and test it.
- Date and number formats in JSON: ISO 8601 handling, decimal as number vs string, long values beyond 2^53.
- Newtonsoft settings in code (`JsonSerializerSettings`, converters, `[JsonProperty]`) must be carried over exactly.

## Data access
- EF Core change tracking, `SaveChanges`, lazy loading proxies and query filters differ from JPA's persistence context, flush modes and fetch types. Map each query's loading behaviour explicitly and test N+1 behaviour.
- EF Core `AsNoTracking`, global query filters (soft delete, multi-tenancy) need explicit replacements.
- Default transaction behaviour: EF wraps `SaveChanges` in a transaction; Spring needs `@Transactional`. Isolation levels and `TransactionScope` semantics must be replicated.
- SQL generation differences (string comparison case sensitivity, collation, null ordering, paging) can change results; compare actual SQL and results.
- Concurrency tokens (`[Timestamp]`, `RowVersion`) map to `@Version`; behaviour on conflict must match.

## HTTP and web
- Model binding precedence, route matching case-sensitivity, trailing slash handling, content negotiation and default error bodies (ProblemDetails) differ. Preserve the contract with contract tests.
- Status codes for validation failures (400 vs 422), for missing resources, and for unhandled exceptions must be identical.
- Cookie, CORS, anti-forgery and redirect defaults differ between the frameworks.

## Configuration and environment
- Configuration key hierarchy (`Section:Key` and `Section__Key`) vs Spring relaxed binding (`SECTION_KEY`); environment variable naming must be mapped.
- `appsettings.{Environment}.json` layering vs Spring profiles; check precedence rules.
- Culture and time zone are process-level in .NET; set `-Duser.timezone` and locale explicitly if the behaviour depends on them.
