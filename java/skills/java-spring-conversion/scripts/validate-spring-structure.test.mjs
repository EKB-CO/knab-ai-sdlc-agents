import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { DOMAINS, forEachDomain, javaFolder } from '../../convert/scripts/_testing-domains.mjs'
import { main, validateSpringStructure } from './validate-spring-structure.mjs'

const [ANY] = DOMAINS

function write(root, rel, text) {
  const file = path.join(root, rel)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, text)
}

/** A target with the bootstrap class and `files`, whose paths start at the base package. */
function app(d, files = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  const all = {
    [`${d.app}.java`]: `package ${d.basePackage};

import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class ${d.app} {}
`,
    ...files,
  }
  for (const [rel, text] of Object.entries(all)) if (text !== null) write(root, `${javaFolder(d)}/${rel}`, text)
  return root
}

/** Asserts that a problem of `file` matches `pattern`. */
function problemIn(problems, file, pattern) {
  assert.ok(problems.some((p) => p.includes(`/${file}: `) && pattern.test(p)), `no problem of ${file} matches ${pattern}:\n${problems.join('\n')}`)
}

forEachDomain('accepts a layered Spring target', (d) => {
  const root = app(d, {
    [`web/${d.type}Controller.java`]: `package ${d.basePackage}.web;\n@org.springframework.web.bind.annotation.RestController\npublic class ${d.type}Controller {}\n`,
    [`service/${d.type}Service.java`]: `package ${d.basePackage}.service;\n@org.springframework.stereotype.Service\npublic class ${d.type}Service {}\n`,
    [`repository/${d.type}Repository.java`]: `package ${d.basePackage}.repository;\npublic interface ${d.type}Repository extends JpaRepository<${d.type}, Long> {}\n`,
    [`entity/${d.type}.java`]: `package ${d.basePackage}.entity;\n@jakarta.persistence.Entity\npublic class ${d.type} {}\n`,
  })
  assert.deepEqual(validateSpringStructure(root), [])
})

forEachDomain('rejects monolithic Application.java implementation code', (d) => {
  const root = app(d, {
    [`${d.app}.java`]: `package ${d.basePackage};

@org.springframework.boot.autoconfigure.SpringBootApplication
public class ${d.app} {}

@org.springframework.web.bind.annotation.RestController
class ${d.type}Controller {}

@org.springframework.stereotype.Service
class ${d.type}Service {}
`,
  })
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /multiple top-level types/)
  assert.match(problems, /Application\.java must not contain @RestController/)
  assert.match(problems, /Application\.java must not contain @Service/)
})

test('a bootstrap class without @SpringBootApplication is found, also next to a business type with that suffix', () => {
  const d = DOMAINS.find((one) => one.type.endsWith('Application'))
  const root = app(d, {
    [`${d.app}.java`]: `package ${d.basePackage};\npublic class ${d.app} {}\n`,
    [`entity/${d.type}.java`]: `package ${d.basePackage}.entity;\n@Entity\npublic class ${d.type} {}\n`,
  })
  const problems = validateSpringStructure(root)
  assert.equal(problems.length, 1, problems.join('\n'))
  problemIn(problems, `${d.app}.java`, /only the Spring Boot bootstrap class/)
})

forEachDomain('rejects root-package and misplaced Spring stereotypes', (d) => {
  const root = app(d, {
    [`${d.type}Controller.java`]: `package ${d.basePackage};\n@org.springframework.web.bind.annotation.RestController\npublic class ${d.type}Controller {}\n`,
    [`web/${d.type}Service.java`]: `package ${d.basePackage}.web;\n@org.springframework.stereotype.Service\npublic class ${d.type}Service {}\n`,
    [`service/${d.type}Repository.java`]: `package ${d.basePackage}.service;\npublic interface ${d.type}Repository extends JpaRepository<${d.type}, Long> {}\n`,
  })
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /root package/)
  assert.match(problems, /@RestController classes must be under the web package/)
  assert.match(problems, /@Service classes must be under the service package/)
  assert.match(problems, /JpaRepository interfaces must be under the repository package/)
})

forEachDomain('rejects controllers with repository or JDBC dependencies', (d) => {
  const root = app(d, {
    [`web/${d.type}Controller.java`]: `package ${d.basePackage}.web;

import ${d.basePackage}.repository.${d.type}Repository;
import org.springframework.jdbc.core.JdbcTemplate;

@org.springframework.web.bind.annotation.RestController
public class ${d.type}Controller {
  private final ${d.type}Repository ${d.variable};
  private final JdbcTemplate jdbc;
  public ${d.type}Controller(${d.type}Repository ${d.variable}, JdbcTemplate jdbc) {
    this.${d.variable} = ${d.variable};
    this.jdbc = jdbc;
  }
}
`,
    [`repository/${d.type}Repository.java`]: `package ${d.basePackage}.repository;\npublic interface ${d.type}Repository {}\n`,
  })
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /web classes must not depend on the repository package/)
  assert.match(problems, /web classes must not use JDBC, JPA or DataSource APIs directly/)
})

test('main returns 3 for structure failures and 0 for valid targets', () => {
  const root = app(ANY)
  const log = console.log
  const error = console.error
  console.log = () => {}
  console.error = () => {}
  try {
    assert.equal(main([root]), 0)
    write(root, `${javaFolder(ANY)}/Bad.java`, `package ${ANY.basePackage};\npublic class Bad {}\n`)
    assert.equal(main([root]), 3)
  } finally {
    console.log = log
    console.error = error
  }
})

// --- code style (targets/spring/code-style.md) ---

/** A controller of the domain's resource with the given imports and body. */
const controller = (d, imports, body) => `package ${d.basePackage}.web;
${imports}
@RestController
@RequestMapping("/${d.plural}")
public class ${d.type}Controller {
${body}
}
`

const dtoImports = (d) => `import ${d.basePackage}.dto.${d.type}Response;\nimport ${d.basePackage}.dto.Create${d.type}Request;`

/** The problems of a small idiomatic target; `changes` replaces or adds files (null removes one). */
function problemsOf(d, changes = {}) {
  return validateSpringStructure(app(d, {
    [`web/${d.type}Controller.java`]: controller(
      d,
      `${dtoImports(d)}\nimport ${d.basePackage}.service.${d.type}Service;`,
      `  private final ${d.type}Service ${d.variable};
  public ${d.type}Controller(${d.type}Service ${d.variable}) { this.${d.variable} = ${d.variable}; }
  @GetMapping
  public List<${d.type}Response> list() { return ${d.variable}.list(); }
  @PostMapping
  public ResponseEntity<${d.type}Response> create(@Valid @RequestBody Create${d.type}Request request) {
    return ResponseEntity.status(HttpStatus.CREATED).body(${d.variable}.create(request));
  }
  @DeleteMapping("/{id}")
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void delete(@PathVariable long id) { ${d.variable}.delete(id); }`,
    ),
    'web/GlobalExceptionHandler.java': `package ${d.basePackage}.web;
import ${d.basePackage}.dto.ErrorResponse;
@RestControllerAdvice
public class GlobalExceptionHandler {
  private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);
  @ExceptionHandler(Exception.class)
  public ResponseEntity<ErrorResponse> unexpected(Exception exception) {
    log.error("Unexpected error", exception);
    return ResponseEntity.internalServerError().body(new ErrorResponse("Internal server error"));
  }
}
`,
    'web/RequestIdFilter.java': `package ${d.basePackage}.web;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
@Component
public class RequestIdFilter extends OncePerRequestFilter {
  @Override
  protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain) {}
}
`,
    [`service/${d.type}Service.java`]: `package ${d.basePackage}.service;
${dtoImports(d)}
@Service
public class ${d.type}Service {
  @Transactional
  public ${d.type}Response create(Create${d.type}Request request) { return null; }
}
`,
    [`entity/${d.type}.java`]: `package ${d.basePackage}.entity;\n@Entity\n@Table(name = "${d.table}")\npublic class ${d.type} {}\n`,
    [`dto/${d.type}Response.java`]: `package ${d.basePackage}.dto;\npublic record ${d.type}Response(long id, String name) {}\n`,
    [`dto/Create${d.type}Request.java`]: `package ${d.basePackage}.dto;\npublic record Create${d.type}Request(@NotBlank(message = "name must be a non-empty string") String name) {}\n`,
    'dto/ErrorResponse.java': `package ${d.basePackage}.dto;\npublic record ErrorResponse(String error) {}\n`,
    ...changes,
  }))
}

forEachDomain('accepts idiomatic Spring code, with servlet types in a filter', (d) => {
  assert.deepEqual(problemsOf(d), [])
})

// Such a controller answers every request correctly, so only a style check finds it.
forEachDomain('rejects a controller that handles HTTP by hand', (d) => {
  const byHand = controller(
    d,
    `import ${d.basePackage}.dto.${d.type}Response;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import java.io.InputStream;
import java.util.zip.GZIPInputStream;`,
    `  @GetMapping({"", "/"})
  public List<${d.type}Response> list() { return service.list(); }
  @PostMapping({"", "/"})
  public ResponseEntity<?> create(HttpServletRequest request) {
    byte[] requestBody = request.getInputStream().readNBytes(MAX_WIRE_BODY_BYTES + 1);
    InputStream input = new GZIPInputStream(new ByteArrayInputStream(requestBody));
    JsonNode json = objectMapper.reader().readTree(new String(requestBody, charset));
    return ResponseEntity.status(HttpStatus.CREATED).body(service.create(json.get("name")));
  }`,
  )
  const file = `${d.type}Controller.java`
  const problems = problemsOf(d, { [`web/${file}`]: byHand, [`service/${d.type}Service.java`]: null })
  problemIn(problems, file, /HttpServletRequest/)
  problemIn(problems, file, /JsonNode, ObjectMapper/)
  problemIn(problems, file, /java\.util\.zip/)
  problemIn(problems, file, /ResponseEntity<\?>/)
  problemIn(problems, file, /trailing slash/)
  problemIn(problems, `Create${d.type}Request.java`, /not used/)
})

test('rejects moving the request parsing to a helper class', () => {
  const problems = problemsOf(ANY, {
    'web/BodyReader.java': `package ${ANY.basePackage}.web;\nimport jakarta.servlet.http.HttpServletRequest;\npublic class BodyReader {}\n`,
    'service/BodyParser.java': `package ${ANY.basePackage}.service;\nimport jakarta.servlet.http.HttpServletRequest;\npublic class BodyParser {}\n`,
  })
  problemIn(problems, 'BodyReader.java', /HttpServletRequest/)
  problemIn(problems, 'BodyParser.java', /HttpServletRequest/)
})

forEachDomain('rejects untyped values in bodies, services and DTOs', (d) => {
  const problems = problemsOf(d, {
    [`web/${d.type}Controller.java`]: controller(
      d,
      dtoImports(d),
      `  @PostMapping\n  public ${d.type}Response create(@Valid @RequestBody Map<String, Object> body) { return null; }`,
    ),
    [`service/${d.type}Service.java`]: `package ${d.basePackage}.service;\n@Service\npublic class ${d.type}Service {\n  public ${d.type}Response create(@Nullable Object nameValue) { return null; }\n  @Override\n  public boolean equals(Object other) { return true; }\n}\n`,
    [`dto/Create${d.type}Request.java`]: `package ${d.basePackage}.dto;\npublic record Create${d.type}Request(@JsonProperty("name") @Nullable Object name) {}\n`,
  })
  problemIn(problems, `${d.type}Controller.java`, /@RequestBody must be a typed DTO/)
  problemIn(problems, `${d.type}Service.java`, /method create takes an Object/)
  problemIn(problems, `Create${d.type}Request.java`, /Object/)
  assert.doesNotMatch(problems.join('\n'), /equals/)
})

forEachDomain('rejects a request DTO with constraints that nothing validates', (d) => {
  const file = `web/${d.type}Controller.java`
  const body = (annotations) => ({
    [file]: controller(d, dtoImports(d), `  @PostMapping\n  public ${d.type}Response create(${annotations} Create${d.type}Request request) { return null; }`),
  })
  problemIn(problemsOf(d, body('@RequestBody')), `${d.type}Controller.java`, new RegExp(`Create${d.type}Request has constraints but no @Valid`))
  assert.deepEqual(problemsOf(d, body('@RequestBody @Valid')), [])
  assert.deepEqual(problemsOf(d, body('@RequestBody(required = false) @Validated(Create.class)')), [])
})

test('rejects a hand-built data source and an unlogged catch-all handler', () => {
  const problems = problemsOf(ANY, {
    'config/DatabaseConfiguration.java': `package ${ANY.basePackage}.config;\nimport com.zaxxer.hikari.HikariConfig;\n@Configuration\npublic class DatabaseConfiguration {\n  @Bean\n  public DataSource dataSource() {\n    HikariConfig config = new HikariConfig();\n    return new HikariDataSource(config);\n  }\n}\n`,
    'web/GlobalExceptionHandler.java': `package ${ANY.basePackage}.web;
import ${ANY.basePackage}.dto.ErrorResponse;
@RestControllerAdvice
public class GlobalExceptionHandler {
  @ExceptionHandler(NotFoundException.class)
  public ErrorResponse notFound(NotFoundException exception) { log.debug("x"); return new ErrorResponse("Not found"); }
  @ExceptionHandler(Exception.class)
  public ErrorResponse unexpected(Exception exception) { return new ErrorResponse("Internal server error"); }
}
`,
  })
  problemIn(problems, 'DatabaseConfiguration.java', /application\.yml/)
  problemIn(problems, 'GlobalExceptionHandler.java', /does not log/)
})

forEachDomain('rejects a second exception handler class', (d) => {
  const problems = problemsOf(d, { [`web/${d.type}ExceptionHandler.java`]: `package ${d.basePackage}.web;\n@RestControllerAdvice\npublic class ${d.type}ExceptionHandler {}\n` })
  assert.match(problems.join('\n'), /more than one @RestControllerAdvice/)
})

test('ignores comments and strings', () => {
  assert.deepEqual(problemsOf(ANY, {
    'web/HealthController.java': `package ${ANY.basePackage}.web;\n// Not HttpServletRequest\n/** ObjectMapper, ResponseEntity<?> */\n@RestController\npublic class HealthController {\n  String text = "JsonNode";\n}\n`,
  }), [])
})
