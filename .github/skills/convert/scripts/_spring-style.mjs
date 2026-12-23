// Code style of generated Spring classes: the checkable part of targets/spring/code-style.md.
// Used and tested through validate-spring-structure.mjs.

const SERVLET = /\b(?:HttpServletRequest|HttpServletResponse|ServletRequest|ServletResponse|ServletInputStream|ServletOutputStream)\b/g
const HAND_PARSED = /\b(?:ObjectMapper|JsonMapper|JsonNode|JsonParser|ObjectNode)\b/g
// Spring hands the raw request to these on purpose.
const SERVLET_OWNERS =
  /\b(?:extends|implements)\b[^{]*\b(?:\w*Filter|(?:Async)?HandlerInterceptor|HandlerMethodArgumentResolver|AuthenticationEntryPoint|AccessDeniedHandler|\w*(?:Success|Failure)Handler)\b|@(?:Rest)?ControllerAdvice\b/
const CONSTRAINT =
  /@(?:NotNull|NotBlank|NotEmpty|Null|Size|Min|Max|DecimalMin|DecimalMax|Digits|Positive|PositiveOrZero|Negative|NegativeOrZero|Pattern|Email|Past|PastOrPresent|Future|FutureOrPresent|AssertTrue|AssertFalse|Valid)\b/

/** Java code with comments removed and the contents of strings emptied, except in `keep`. */
export function javaCode(text, { strings = false } = {}) {
  return text.replace(/"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])+'|\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, (token) => {
    if (token.startsWith('/')) return ' '
    return strings || token.startsWith("'") ? token : '""'
  })
}

/** Text between the bracket at `open` and its partner. */
function balanced(code, open) {
  const pairs = { '(': ')', '{': '}' }
  const close = pairs[code[open]]
  let depth = 0
  for (let i = open; i < code.length; i += 1) {
    if (code[i] === code[open]) depth += 1
    else if (code[i] === close && --depth === 0) return code.slice(open + 1, i)
  }
  return code.slice(open + 1)
}

function splitParameters(list) {
  const parts = []
  let depth = 0
  let current = ''
  for (const char of list) {
    if ('(<{['.includes(char)) depth += 1
    if (')>}]'.includes(char)) depth -= 1
    if (char === ',' && depth === 0) {
      parts.push(current.trim())
      current = ''
    } else current += char
  }
  return current.trim() ? [...parts, current.trim()] : parts
}

/** Type of a parameter such as `@Valid @RequestBody(required = false) final Foo<Bar> name`. */
function parameterType(parameter) {
  let rest = parameter
  for (;;) {
    const annotation = /^\s*(?:final\s+)?@[\w.]+\s*/.exec(rest)
    if (!annotation) break
    rest = rest.slice(annotation[0].length)
    if (rest.startsWith('(')) rest = rest.slice(balanced(rest, 0).length + 2)
  }
  return rest.replace(/^\s*final\s+/, '').replace(/\s+\w+\s*$/, '').trim()
}

function publicMethods(code) {
  return [...code.matchAll(/\bpublic\s+(?:static\s+|final\s+|synchronized\s+)*(?:<[^>{(]+>\s+)?[\w.<>?,[\]@ ]+?\s+(\w+)\s*\(/g)].map((match) => ({
    name: match[1],
    parameters: splitParameters(balanced(code, match.index + match[0].length - 1)),
  }))
}

const unique = (matches) => [...new Set(matches ?? [])].sort().join(', ')

function controllerProblems(code, text, add) {
  const parsed = unique(code.match(HAND_PARSED))
  if (parsed) add(`controllers must not parse JSON themselves (${parsed}): take an @Valid @RequestBody DTO`)
  if (/\b(?:InputStream|OutputStream|ByteArrayInputStream|Charset)\b/.test(code)) add('controllers must not read streams or charsets: Spring does it')
  if (/\bResponseEntity<\s*(?:\?|Object)\s*>/.test(code)) add('ResponseEntity<?> hides the response: return a DTO or ResponseEntity<ConcreteType>')
  for (const mapping of javaCode(text, { strings: true }).matchAll(/@\w*Mapping\s*\(\s*(?:(?:value|path)\s*=\s*)?\{([^}]*)\}/g)) {
    const paths = [...mapping[1].matchAll(/"([^"]*)"/g)].map((match) => match[1])
    if (paths.some((one) => paths.includes(`${one}/`))) add('do not map a path again with a trailing slash: that is an HTTP detail to list in the report')
  }
}

function requestBodies(code) {
  return [...code.matchAll(/@(?:PostMapping|PutMapping|PatchMapping|DeleteMapping|GetMapping|RequestMapping)\b/g)].flatMap((match) => {
    const method = /\b(\w+)\s*\((?=[^)]*@RequestBody)/.exec(code.slice(match.index))
    if (!method) return []
    return splitParameters(balanced(code, match.index + method.index + method[0].length - 1)).filter((p) => /@RequestBody\b/.test(p))
  })
}

function unloggedCatchAll(code) {
  for (const match of code.matchAll(/@ExceptionHandler\b\s*(\([^)]*\))?/g)) {
    const rest = code.slice(match.index + match[0].length)
    const open = rest.indexOf('{')
    if (open === -1) continue
    const caught = match[1] ?? rest.slice(0, open)
    if (/\b(?:Exception|Throwable)(?:\.class|\s+\w+)/.test(caught) && !/\blog(?:ger)?\s*\.\s*\w+\(|\blog(?:ger)?\s*\.at/i.test(balanced(rest, open))) return true
  }
  return false
}

/**
 * files: [{ file, name, layer, text }] of src/main/java, layer being the first package below the base package.
 * add(file, message) reports a problem.
 */
export function styleProblems(files, add) {
  const sources = files.map((entry) => ({ ...entry, code: javaCode(entry.text), type: entry.name.replace(/\.java$/, '') }))
  const dtos = new Map(sources.filter((s) => s.layer === 'dto' && s.type !== 'package-info').map((s) => [s.type, s]))
  const advices = []

  for (const source of sources) {
    const { code, layer, type } = source
    const report = (message) => add(source.file, message)
    const isController = /@(?:[A-Za-z_]\w*\.)*(?:Rest)?Controller\b/.test(code)

    if (['web', 'service', 'repository', 'dto', 'entity'].includes(layer) && !SERVLET_OWNERS.test(code)) {
      const servlet = unique(code.match(SERVLET))
      if (servlet) report(`only filters and interceptors may use the servlet API (${servlet}): declare typed parameters`)
    }
    if (layer === 'web' && /\bjava\.util\.zip\b/.test(code)) report('java.util.zip in the web layer: the server handles compression, list the difference in the report')
    if (isController) controllerProblems(code, source.text, report)
    for (const parameter of isController ? new Set(requestBodies(code)) : []) {
      const bodyType = parameterType(parameter)
      if (/^(?:java\.util\.)?(?:Object|Map|HashMap|JsonNode)\b/.test(bodyType)) report('@RequestBody must be a typed DTO, not ' + bodyType)
      const dto = dtos.get(bodyType.replace(/^List<(\w+)>$/, '$1'))
      if (dto && CONSTRAINT.test(dto.code) && !/@(?:Valid|Validated)\b/.test(parameter)) report(`${bodyType} has constraints but no @Valid, so nothing checks them`)
    }
    if (layer === 'service') {
      for (const method of publicMethods(code)) {
        if (method.name !== 'equals' && method.parameters.some((p) => parameterType(p) === 'Object')) {
          report(`method ${method.name} takes an Object: use the real type and validate it in the request DTO`)
        }
      }
    }
    if (layer === 'dto') {
      const record = new RegExp(`\\brecord\\s+${type}\\s*(?:<[^>]*>)?\\s*\\(`).exec(code)
      const components = record ? splitParameters(balanced(code, record.index + record[0].length - 1)) : []
      if (components.some((p) => parameterType(p) === 'Object')) report('DTO field of type Object: use the real type')
    }
    if (dtos.has(type) && dtos.get(type) === source && !sources.some((other) => other !== source && new RegExp(`\\b${type}\\b`).test(other.code))) {
      report('this DTO is not used by any class: use it or remove it')
    }
    if (/\bnew\s+(?:HikariDataSource|HikariConfig|DriverManagerDataSource|PGSimpleDataSource)\b/.test(code)) {
      report('do not build the DataSource by hand: set spring.datasource.* in application.yml')
    }
    if (/@(?:[A-Za-z_]\w*\.)*(?:Rest)?ControllerAdvice\b/.test(code)) {
      advices.push(source)
      if (unloggedCatchAll(code)) report('the handler for every other exception does not log it: the cause of a 500 is lost')
    }
  }
  if (advices.length > 1) {
    add(advices[1].file, `more than one @RestControllerAdvice (${advices.map((s) => s.type).sort().join(', ')}): keep one GlobalExceptionHandler`)
  }
}
