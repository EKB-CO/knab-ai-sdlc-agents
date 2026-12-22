import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { main, validateSpringStructure } from './validate-spring-structure.mjs'

function write(root, rel, text) {
  const file = path.join(root, rel)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, text)
}

function app(root) {
  write(
    root,
    'src/main/java/com/example/store/StoreApplication.java',
    `package com.example.store;

import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class StoreApplication {}
`,
  )
}

test('accepts a layered Spring target', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  write(root, 'src/main/java/com/example/store/web/OrdersController.java', 'package com.example.store.web;\n@org.springframework.web.bind.annotation.RestController\npublic class OrdersController {}\n')
  write(root, 'src/main/java/com/example/store/service/OrderService.java', 'package com.example.store.service;\n@org.springframework.stereotype.Service\npublic class OrderService {}\n')
  write(root, 'src/main/java/com/example/store/repository/OrderRepository.java', 'package com.example.store.repository;\npublic interface OrderRepository extends JpaRepository<OrderEntity, Long> {}\n')
  write(root, 'src/main/java/com/example/store/entity/OrderEntity.java', 'package com.example.store.entity;\n@jakarta.persistence.Entity\npublic class OrderEntity {}\n')
  assert.deepEqual(validateSpringStructure(root), [])
})

test('rejects monolithic Application.java implementation code', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  write(
    root,
    'src/main/java/com/example/store/StoreApplication.java',
    `package com.example.store;

@org.springframework.boot.autoconfigure.SpringBootApplication
public class StoreApplication {}

@org.springframework.web.bind.annotation.RestController
class StoreController {}

@org.springframework.stereotype.Service
class OrderService {}
`,
  )
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /multiple top-level types/)
  assert.match(problems, /Application\.java must not contain @RestController/)
  assert.match(problems, /Application\.java must not contain @Service/)
})

test('rejects root-package and misplaced Spring stereotypes', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  write(root, 'src/main/java/com/example/store/OrdersController.java', 'package com.example.store;\n@org.springframework.web.bind.annotation.RestController\npublic class OrdersController {}\n')
  write(root, 'src/main/java/com/example/store/web/OrderService.java', 'package com.example.store.web;\n@org.springframework.stereotype.Service\npublic class OrderService {}\n')
  write(root, 'src/main/java/com/example/store/service/OrderRepository.java', 'package com.example.store.service;\npublic interface OrderRepository extends JpaRepository<OrderEntity, Long> {}\n')
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /root package/)
  assert.match(problems, /@RestController classes must be under the web package/)
  assert.match(problems, /@Service classes must be under the service package/)
  assert.match(problems, /JpaRepository interfaces must be under the repository package/)
})

test('rejects controllers with repository or JDBC dependencies', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  write(
    root,
    'src/main/java/com/example/store/web/OrdersController.java',
    `package com.example.store.web;

import com.example.store.repository.OrderRepository;
import org.springframework.jdbc.core.JdbcTemplate;

@org.springframework.web.bind.annotation.RestController
public class OrdersController {
  private final OrderRepository orders;
  private final JdbcTemplate jdbc;
  public OrdersController(OrderRepository orders, JdbcTemplate jdbc) {
    this.orders = orders;
    this.jdbc = jdbc;
  }
}
`,
  )
  write(root, 'src/main/java/com/example/store/repository/OrderRepository.java', 'package com.example.store.repository;\npublic interface OrderRepository {}\n')
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /web classes must not depend on the repository package/)
  assert.match(problems, /web classes must not use JDBC, JPA or DataSource APIs directly/)
})

test('main returns 3 for structure failures and 0 for valid targets', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  const log = console.log
  const error = console.error
  console.log = () => {}
  console.error = () => {}
  try {
    assert.equal(main([root]), 0)
    write(root, 'src/main/java/com/example/store/Bad.java', 'package com.example.store;\npublic class Bad {}\n')
    assert.equal(main([root]), 3)
  } finally {
    console.log = log
    console.error = error
  }
})

// --- code style (targets/spring/code-style.md) ---

const BASE = 'src/main/java/com/example/store'

/** A small idiomatic target; `changes` replaces or adds files (null removes one). */
function target(changes = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-style-'))
  app(root)
  const files = {
    'web/CategoryController.java': `package com.example.store.web;
import com.example.store.dto.CategoryResponse;
import com.example.store.dto.CreateCategoryRequest;
import com.example.store.service.CategoryService;
@RestController
@RequestMapping("/categories")
public class CategoryController {
  private final CategoryService categories;
  public CategoryController(CategoryService categories) { this.categories = categories; }
  @GetMapping
  public List<CategoryResponse> list() { return categories.list(); }
  @PostMapping
  public ResponseEntity<CategoryResponse> create(@Valid @RequestBody CreateCategoryRequest request) {
    return ResponseEntity.status(HttpStatus.CREATED).body(categories.create(request));
  }
  @DeleteMapping("/{id}")
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void delete(@PathVariable long id) { categories.delete(id); }
}
`,
    'web/GlobalExceptionHandler.java': `package com.example.store.web;
import com.example.store.dto.ErrorResponse;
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
    'web/RequestIdFilter.java': `package com.example.store.web;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
@Component
public class RequestIdFilter extends OncePerRequestFilter {
  @Override
  protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain) {}
}
`,
    'service/CategoryService.java': `package com.example.store.service;
import com.example.store.dto.CategoryResponse;
import com.example.store.dto.CreateCategoryRequest;
@Service
public class CategoryService {
  @Transactional
  public CategoryResponse create(CreateCategoryRequest request) { return null; }
}
`,
    'dto/CategoryResponse.java': 'package com.example.store.dto;\npublic record CategoryResponse(long id, String name) {}\n',
    'dto/CreateCategoryRequest.java': 'package com.example.store.dto;\npublic record CreateCategoryRequest(@NotBlank(message = "name must be a non-empty string") String name) {}\n',
    'dto/ErrorResponse.java': 'package com.example.store.dto;\npublic record ErrorResponse(String error) {}\n',
    ...changes,
  }
  for (const [rel, text] of Object.entries(files)) if (text !== null) write(root, `${BASE}/${rel}`, text)
  return root
}

const problemsOf = (changes) => validateSpringStructure(target(changes)).join('\n')

const controller = (imports, body) => `package com.example.store.web;
${imports}
@RestController
@RequestMapping("/categories")
public class CategoryController {
${body}
}
`

test('accepts idiomatic Spring code, with servlet types in a filter', () => {
  assert.deepEqual(validateSpringStructure(target()), [])
})

// Trimmed from the first real node-spring run: this passed every check.
const BAD_CONTROLLER = controller(
  `import com.example.store.dto.CategoryResponse;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import java.io.InputStream;
import java.util.zip.GZIPInputStream;`,
  `  @GetMapping({"", "/"})
  public List<CategoryResponse> list() { return categoryService.list(); }
  @PostMapping({"", "/"})
  public ResponseEntity<?> create(HttpServletRequest request) {
    byte[] requestBody = request.getInputStream().readNBytes(MAX_WIRE_BODY_BYTES + 1);
    InputStream input = new GZIPInputStream(new ByteArrayInputStream(requestBody));
    JsonNode json = objectMapper.reader().readTree(new String(requestBody, charset));
    return ResponseEntity.status(HttpStatus.CREATED).body(categoryService.create(json.get("name")));
  }`,
)

test('rejects the hand-written HTTP controller of the first real run', () => {
  const problems = problemsOf({ 'web/CategoryController.java': BAD_CONTROLLER, 'service/CategoryService.java': null })
  assert.match(problems, /CategoryController\.java: .*HttpServletRequest/)
  assert.match(problems, /CategoryController\.java: .*JsonNode, ObjectMapper/)
  assert.match(problems, /CategoryController\.java: .*java\.util\.zip/)
  assert.match(problems, /CategoryController\.java: .*ResponseEntity<\?>/)
  assert.match(problems, /CategoryController\.java: .*trailing slash/)
  assert.match(problems, /CreateCategoryRequest\.java: .*not used/)
})

test('rejects moving the request parsing to a helper class', () => {
  const problems = problemsOf({
    'web/BodyReader.java': 'package com.example.store.web;\nimport jakarta.servlet.http.HttpServletRequest;\npublic class BodyReader {}\n',
    'service/BodyParser.java': 'package com.example.store.service;\nimport jakarta.servlet.http.HttpServletRequest;\npublic class BodyParser {}\n',
  })
  assert.match(problems, /BodyReader\.java: .*HttpServletRequest/)
  assert.match(problems, /BodyParser\.java: .*HttpServletRequest/)
})

test('rejects untyped values in bodies, services and DTOs', () => {
  const problems = problemsOf({
    'web/CategoryController.java': controller(
      'import com.example.store.dto.CategoryResponse;\nimport com.example.store.dto.CreateCategoryRequest;',
      '  @PostMapping\n  public CategoryResponse create(@Valid @RequestBody Map<String, Object> body) { return null; }',
    ),
    'service/CategoryService.java': 'package com.example.store.service;\n@Service\npublic class CategoryService {\n  public CategoryResponse create(@Nullable Object nameValue) { return null; }\n  @Override\n  public boolean equals(Object other) { return true; }\n}\n',
    'dto/CreateCategoryRequest.java': 'package com.example.store.dto;\npublic record CreateCategoryRequest(@JsonProperty("name") @Nullable Object name) {}\n',
  })
  assert.match(problems, /CategoryController\.java: @RequestBody must be a typed DTO/)
  assert.match(problems, /CategoryService\.java: method create takes an Object/)
  assert.match(problems, /CreateCategoryRequest\.java: .*Object/)
  assert.doesNotMatch(problems, /equals/)
})

test('rejects a request DTO with constraints that nothing validates', () => {
  const body = (annotations) => controller(
    'import com.example.store.dto.CategoryResponse;\nimport com.example.store.dto.CreateCategoryRequest;',
    `  @PostMapping\n  public CategoryResponse create(${annotations} CreateCategoryRequest request) { return null; }`,
  )
  assert.match(problemsOf({ 'web/CategoryController.java': body('@RequestBody') }), /CreateCategoryRequest has constraints but no @Valid/)
  assert.equal(problemsOf({ 'web/CategoryController.java': body('@RequestBody @Valid') }), '')
  assert.equal(problemsOf({ 'web/CategoryController.java': body('@RequestBody(required = false) @Validated(Create.class)') }), '')
})

test('rejects a hand-built data source and an unlogged catch-all handler', () => {
  const problems = problemsOf({
    'config/DatabaseConfiguration.java': 'package com.example.store.config;\nimport com.zaxxer.hikari.HikariConfig;\n@Configuration\npublic class DatabaseConfiguration {\n  @Bean\n  public DataSource dataSource() {\n    HikariConfig config = new HikariConfig();\n    return new HikariDataSource(config);\n  }\n}\n',
    'web/GlobalExceptionHandler.java': `package com.example.store.web;
import com.example.store.dto.ErrorResponse;
@RestControllerAdvice
public class GlobalExceptionHandler {
  @ExceptionHandler(NotFoundException.class)
  public ErrorResponse notFound(NotFoundException exception) { log.debug("x"); return new ErrorResponse("Not found"); }
  @ExceptionHandler(Exception.class)
  public ErrorResponse unexpected(Exception exception) { return new ErrorResponse("Internal server error"); }
}
`,
  })
  assert.match(problems, /DatabaseConfiguration\.java: .*application\.yml/)
  assert.match(problems, /GlobalExceptionHandler\.java: .*does not log/)
})

test('rejects a second exception handler class', () => {
  const problems = problemsOf({ 'web/CategoryExceptionHandler.java': 'package com.example.store.web;\n@RestControllerAdvice\npublic class CategoryExceptionHandler {}\n' })
  assert.match(problems, /more than one @RestControllerAdvice/)
})

test('ignores comments and strings', () => {
  assert.equal(problemsOf({
    'web/HealthController.java': 'package com.example.store.web;\n// Not HttpServletRequest\n/** ObjectMapper, ResponseEntity<?> */\n@RestController\npublic class HealthController {\n  String text = "JsonNode";\n}\n',
  }), '')
})
