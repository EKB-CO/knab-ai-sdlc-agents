# How generated Spring code looks

For every backend kind (`node-spring`, `dotnet-spring`, `appian-spring`). The result must read like a service that a
Spring developer wrote, not like the source in Java syntax. When this page and a mapping rule disagree, this page wins
for the *form* of the code and the recorded contract wins for *business behaviour*. It also wins over the
package-by-feature advice of other installed Java instructions: this kit uses packages by layer ([layout](layout.md)).

## What must stay exact and what is Spring's job

| Exact, from the original | Spring's normal behaviour, listed in the report |
|---|---|
| routes, methods, status codes | compression, charsets, chunking, `Content-Type` parameters |
| JSON field names, value formats, null fields | header order and framework headers, `ETag`, cookies limits, body size limits |
| validation rules and their messages | upper-case paths, trailing slash, double slash, raw query characters |
| business rules, order of effects, transactions, locks | `Accept` negotiation, odd `Host`, `HEAD`, `OPTIONS` |
| error messages the application itself writes | text trivia of the language, such as which Unicode spaces `trim` removes |
| CORS, authentication and limits **that the source configures** | the same when the source does not configure them |

Never write code to imitate the right column. A client that really depends on such a detail is a decision in
`decisions.md`, and then it is server configuration or a filter, never controller code.

## Controller

Binds, delegates, returns. One line per method is normal. `Item` stands for any resource in the examples
below: real names, fields, rules and messages come from the source project.

```java
@RestController
@RequestMapping("/items")
public class ItemController {
  private final ItemService items;

  public ItemController(ItemService items) {
    this.items = items;
  }

  @GetMapping
  public List<ItemResponse> list() {
    return items.list();
  }

  @PostMapping
  @ResponseStatus(HttpStatus.CREATED)
  public ItemResponse create(@Valid @RequestBody CreateItemRequest request) {
    return items.create(request);
  }

  @DeleteMapping("/{id}")
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void delete(@PathVariable long id) {
    items.delete(id);
  }
}
```

Not this, although it can pass every test:

```java
@PostMapping({"", "/"})
public ResponseEntity<?> create(HttpServletRequest request) {      // untyped in and out
  byte[] body = request.getInputStream().readNBytes(MAX + 1);      // Spring reads the body
  if ("gzip".equals(encoding)) { body = inflate(body); }           // the server's job
  JsonNode json = objectMapper.readTree(new String(body, charset)); // Jackson binds the DTO
  return ResponseEntity.status(201).body(service.create(json.get("name")));
}
```

- No servlet types, streams, `ObjectMapper`, `JsonMapper`, `JsonNode`, `java.util.zip`, `Charset`, `try`/`catch` or business logic.
- `@PathVariable long id`, `@RequestParam(defaultValue = "20") @Min(1) int pageSize`: typed, with constraints. A value
  that does not convert is handled once in the exception handler, with the original's status and message.
- `ResponseEntity<ConcreteType>` only when the status or a header depends on the result.
- Bodies of the original's file uploads and downloads use `MultipartFile` and `Resource`.

## Request and response DTOs

Records with the original's types, rules **and messages**:

```java
public record CreateItemRequest(
    @NotBlank(message = "name must be a non-empty string") String name) {}
```

Rules over several fields: an `@AssertTrue` method or a small custom constraint. Rules that need the database belong to
the service. Every request DTO is used with `@Valid`; a DTO nothing uses is deleted. Never `Object`, `Map` or
`JsonNode` for a known shape. `StrictJsonConfiguration` of the scaffold keeps `5` from becoming `"5"`.

## Service

```java
@Service
@Transactional(readOnly = true)
public class ItemService {
  @Transactional
  public ItemResponse create(CreateItemRequest request) {
    return toResponse(items.save(new Item(request.name())));
  }
}
```

- Typed parameters: a request DTO or plain values, never raw JSON and never `Object`.
- Each business rule of the source is a method or a clearly visible statement with a name from the business
  (`checkTransition`, `checkLimit`), so that the logic ledger can point to it. Keep the source's order of checks: it
  decides which error a client sees.
- What one source transaction does is one `@Transactional` method. `select ... for update` becomes
  `@Lock(LockModeType.PESSIMISTIC_WRITE)` on a repository method, or the same SQL, in the same order.
- Pure calculations (prices, dates, state machines) go to a class without Spring dependencies and get plain unit tests.
- Time comes from an injected `java.time.Clock`. Timers of the source become `@Scheduled` methods that call a service.
- Use the Java standard method for language trivia (`isBlank`, `strip`). Do not rebuild JavaScript or C# functions.

## Persistence

- `JpaRepository` with derived queries or `@Query` first. `JdbcClient` in a `@Repository` class for reports, bulk
  updates and SQL that JPA cannot express; keep that SQL as in the source.
- The data source is configuration only: `spring.datasource.*` in `application.yml`. No `HikariConfig`, no URL parsing.
  When the original uses `postgres://` URLs, document the `JDBC_DATABASE_*` variables in the target's README.
- Several related settings are one `@ConfigurationProperties` record; a single one may be `@Value`.
- **Schema.** An application whose source creates its own tables (a schema file applied at start, migrations) gets that
  schema as a Flyway baseline `src/main/resources/db/migration/V1__baseline.sql` with
  `spring.flyway.baseline-on-migrate: true` and the dependencies `spring-boot-starter-flyway` and
  `org.flywaydb:flyway-database-postgresql`, so that the service also starts on an empty database. A schema owned by
  someone else is only validated. `ddl-auto` is always `validate`.

## Errors

Small exceptions in `service` (`NotFoundException`, `ConflictException`) and **one** `GlobalExceptionHandler` in `web`
for the whole application. The body is a record, `ErrorResponse(String error)` or the original's shape.

```java
@RestControllerAdvice
public class GlobalExceptionHandler {
  private static final Logger LOG = LoggerFactory.getLogger(GlobalExceptionHandler.class);
  private static final String NOT_AN_OBJECT = "Request body must be a JSON object";

  /** Database constraint to the original's message. */
  private static final Map<String, String> CONSTRAINT_MESSAGES =
      Map.of("items_name_key", "Item already exists");

  @ExceptionHandler
  @ResponseStatus(HttpStatus.NOT_FOUND)
  public ErrorResponse notFound(NotFoundException exception) { ... }

  @ExceptionHandler
  @ResponseStatus(HttpStatus.BAD_REQUEST)
  public ErrorResponse invalid(MethodArgumentNotValidException exception) {
    FieldError error = exception.getFieldErrors().getFirst();
    return new ErrorResponse(String.valueOf(error.getDefaultMessage()));
  }

  @ExceptionHandler
  @ResponseStatus(HttpStatus.BAD_REQUEST)
  public ErrorResponse unreadable(HttpMessageNotReadableException exception) {
    if (exception.getCause() instanceof MismatchedInputException mismatch) {
      return new ErrorResponse(wrongTypeMessage(mismatch.getPath()));
    }
    return new ErrorResponse(exception.getCause() == null ? NOT_AN_OBJECT : "Malformed JSON");
  }

  @ExceptionHandler
  public ResponseEntity<ErrorResponse> constraint(DataIntegrityViolationException exception) {
    if (exception.getCause() instanceof ConstraintViolationException violation) {  // org.hibernate.exception
      String message = CONSTRAINT_MESSAGES.get(violation.getConstraintName());
      if (message != null) {
        return ResponseEntity.status(HttpStatus.CONFLICT).body(new ErrorResponse(message));
      }
    }
    return unexpected(exception);
  }

  @ExceptionHandler
  public ResponseEntity<ErrorResponse> unexpected(Exception exception) {
    // Spring's own 4xx answers, such as an unsupported media type, are not server errors.
    if (exception instanceof org.springframework.web.ErrorResponse known
        && known.getStatusCode().is4xxClientError()) {
      return ResponseEntity.status(known.getStatusCode()).body(new ErrorResponse("Invalid request"));
    }
    LOG.error("Unexpected error", exception);
    return ResponseEntity.internalServerError().body(new ErrorResponse("Internal server error"));
  }

  /** A value of the wrong JSON type gets the message of the field's first constraint. */
  private String wrongTypeMessage(List<JsonMappingException.Reference> path) {
    if (path.isEmpty() || path.getLast().getFieldName() == null) {
      return NOT_AN_OBJECT;
    }
    var field = path.getLast();
    Class<?> type = field.getFrom() instanceof Class<?> declared ? declared : field.getFrom().getClass();
    var property = validator.getConstraintsForClass(type).getConstraintsForProperty(field.getFieldName());
    return property == null
        ? NOT_AN_OBJECT
        : property.getConstraintDescriptors().stream()
            .map(ConstraintDescriptor::getMessageTemplate).findFirst().orElse(NOT_AN_OBJECT);
  }
}
```

- Also handle `MethodArgumentTypeMismatchException` (malformed id), `HandlerMethodValidationException` (query
  parameters), `NoResourceFoundException` and `HttpRequestMethodNotSupportedException` as the original answers them.
- Bean Validation does not promise an order. When the original reports only the first wrong field and a recording shows
  two wrong fields at once, choose the error of the first record component.
- Never decide by the text of an exception message, never return `Map.of("error", ...)`, never swallow the cause.
- Do not catch persistence exceptions in a service only to translate them: name the constraint in the handler.
- A `@WebMvcTest` needs `@Import(StrictJsonConfiguration.class)`.

## Checked automatically

`scripts/validate-spring-structure.mjs` (required to close `convert` and `final-verify`) and `ArchitectureRules` reject:
servlet types outside filters and interceptors; hand-parsed JSON, streams, compression and charsets in controllers;
`ResponseEntity<?>`; untyped bodies, DTO fields and service parameters; constraints without `@Valid`; unused DTOs; double
mappings for a trailing slash; a second exception handler class; an unlogged catch-all; a hand-built `DataSource`. Repair
the code; do not move the forbidden code to another class.
