# Java standards (supplement)

Complements [best-practices](best-practices.md). Versions, framework and build tool come from the project's approved configuration; defaults assume Java 21, Spring Boot, Gradle.

## Language
- Use the configured Java version's features where they simplify code: records, sealed types, `switch` expressions, pattern matching, text blocks, `var` for obvious local types.
- Immutability by default; unmodifiable collections at API boundaries; never return `null` collections; `Optional` only as a return type.
- `java.time` for dates, `BigDecimal` for money; be explicit about zones, rounding, `Locale.ROOT` and `StandardCharsets.UTF_8`. Close resources with try-with-resources.

## Structure
- Packages follow the approved architecture (by feature or by layer exactly as stated). One top-level type per file; small cohesive classes; short, shallow methods (aim for cyclomatic complexity <= 8: the CRAP gate punishes more).
- Constructor injection only; no service locators or static mutable state.
- No Lombok unless an ADR approves it.

## Errors and logging
- Specific unchecked domain exceptions for business failures; checked exceptions only at recoverable boundaries. Never swallow exceptions.
- SLF4J, parameterised messages, no secrets or personal data; log once at the boundary that handles the error.

## Spring
- `@ConfigurationProperties` validated at startup; thin controllers; business rules in services or domain types.
- Declare transactions on service methods with explicit read-only or read-write choice; do not rely on lazy loading outside a transaction.
- Bean Validation for input rules; keep message text and error shape stable for existing API consumers.

## Dependencies and style
- Add a dependency only when the architecture or task calls for it; prefer libraries already in the project; manage versions through the framework BOM; vet maintenance status and known vulnerabilities.
- Formatting belongs to the formatter (`spotlessApply`); do not hand-format or debate style in review. Javadoc only for non-obvious contracts.
