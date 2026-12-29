// Finds endpoints, methods, messages, tables and background services in C#.
import { argumentsAt, canonicalPath, classes, closing, directStrings, enclosing, lex, literalIn, opening, lineAt } from './_logic-text.mjs'
import { tablesIn } from './_logic-node.mjs'

const METHOD =
  /(?<=^|[;{}\]>)]\s*|\n\s*)((?:(?:public|private|protected|internal|static|async|override|virtual|sealed|partial|new|unsafe)\s+)+)((?!class\b|record\b|struct\b|interface\b|enum\b|delegate\b|new\b|return\b|const\b|readonly\b)[\w<>?,.[\]() ]+?)\s+(\w+)\s*(?:<[^>()]*>)?\s*\(/g
const RESULT = /^(?:BadRequest|NotFound|Conflict|Problem|ValidationProblem|Unauthorized|UnprocessableEntity|WithMessage|Fail|Failure)$/

// Without a modifier: private members, interface implementations and local functions. One plain type, then a name.
const KEYWORDS = 'public|private|protected|internal|static|async|override|virtual|sealed|abstract|partial|new|unsafe|extern|readonly|required|return|throw|await|yield|else|do|in|is|as|not|and|or|when|case|goto|select|from|where|let|join|orderby|by|on|into|using|global|class|record|struct|interface|enum|delegate|namespace|event|operator|implicit|explicit|const|var|out|ref'
const STATEMENTS = new Set(['if', 'for', 'foreach', 'while', 'switch', 'catch', 'lock', 'using', 'fixed', 'when', 'checked', 'unchecked', 'async', 'delegate'])
const PLAIN_METHOD = new RegExp(
  String.raw`(?<=^|[;{}\]>)]\s*|\n\s*)(?!(?:${KEYWORDS})\b)([\w.]+(?:<[\w<>?,.[\] ]+>)?(?:\[\])?\??)\s+(?:[\w.]+(?:<[\w, ]+>)?\.)?(\w+)\s*(?:<[^>()]*>)?\s*\(`,
  'g',
)
const PROPERTY = /(?<=[;{}\])]\s*|\n\s*)(?:(?:public|private|protected|internal|static|override|virtual|sealed|new)\s+)+((?!class\b|record\b|struct\b|interface\b|enum\b|event\b|const\b)[\w<>?,.[\] ]+?)\s+(\w+)\s*(\{|=>)/g
const CALCULATES = /\s[-+*/%<>]\s|[=!<>]=|=>|\?|&&|\|\||\b(?:if|switch|foreach|for|while)\b/

function methodsOf(source) {
  const { bare } = source.lexed
  const found = []
  const add = (offset, method, open) => {
    const after = closing(bare, open) + 1
    const body = /^\s*(?:where\s[^{;=]*)?(\{|=>)/.exec(bare.slice(after, after + 500))
    if (!body) return
    const start = after + body[0].length - body[1].length
    const end = body[1] === '{' ? closing(bare, start) : expressionEnd(bare, start)
    const type = enclosing(source.classes, offset)
    found.push({ name: type ? `${type.name}.${method}` : method, method, offset, parameters: [open, after - 1], open: start, end, type })
  }
  for (const m of bare.matchAll(METHOD)) add(m.index, m[3], m.index + m[0].length - 1)
  const known = new Set(found.map((f) => f.parameters[0]))
  for (const m of bare.matchAll(PLAIN_METHOD)) {
    const open = m.index + m[0].length - 1
    if (!known.has(open) && !STATEMENTS.has(m[2])) add(m.index, m[2], open)
  }
  return found.sort((a, b) => a.offset - b.offset)
}

/** Properties that calculate something; the others only hold or pass on a value. */
function calculatedProperties(source) {
  const { bare } = source.lexed
  return [...bare.matchAll(PROPERTY)].flatMap((m) => {
    const type = enclosing(source.classes, m.index)
    const start = m.index + m[0].length
    const body = m[3] === '{' ? bare.slice(start, closing(bare, start - 1)) : bare.slice(start, expressionEnd(bare, start))
    return type && CALCULATES.test(body.replace(/\b(?:get|set|init)\s*=>/g, '')) ? [{ name: `${type.name}.${m[2]}`, offset: m.index }] : []
  })
}

function expressionEnd(bare, from) {
  for (let i = from; i < bare.length; i += 1) {
    if ('([{'.includes(bare[i])) i = closing(bare, i)
    else if (bare[i] === ';') return i
  }
  return bare.length
}

/** Attributes about routes written directly before `offset`, as { name, args: [[start, end]] }. */
function attributesBefore(lexed, offset) {
  let from = offset
  for (;;) {
    const trimmed = lexed.bare.slice(0, from).trimEnd()
    if (!trimmed.endsWith(']')) break
    const open = opening(lexed.bare, trimmed.length - 1)
    if (open < 0) return []
    from = open
  }
  return [...lexed.bare.slice(from, offset).matchAll(/(?<=[[,.]\s*)(Route|AcceptVerbs|ApiController|Http(?:Get|Post|Put|Delete|Patch|Head|Options))(?:Attribute)?\b\s*(\()?/g)].map((m) => ({
    name: m[1],
    args: m[2] ? argumentsAt(lexed, from + m.index + m[0].length - 1) : [],
  }))
}

/** Reads a path that is a literal or a constant; null when it is only known at run time. */
function pathReader(sources) {
  const written = (lexed, range) => {
    const value = literalIn(lexed, range)
    // "{}" in an interpolated string is an expression, not a path parameter.
    return value !== null && value.includes('{}') && /^\s*@?\$/.test(lexed.code.slice(...range)) ? null : value
  }
  const constants = new Map()
  for (const { lexed, classes: types } of sources) {
    for (const m of lexed.bare.matchAll(/\b(?:const|static\s+readonly)\s+string\s+(\w+)\s*=/g)) {
      const start = m.index + m[0].length
      const value = written(lexed, [start, expressionEnd(lexed.bare, start)])
      const type = enclosing(types, m.index)?.name
      for (const key of [m[1], `${type}.${m[1]}`]) constants.set(key, constants.has(key) && constants.get(key) !== value ? null : value)
    }
  }
  return (lexed, [start, end]) => {
    const name = /^\s*(?:template\s*:\s*)?/.exec(lexed.bare.slice(start, end))[0].length
    const range = [start + name, end]
    const reference = /^(?:\w+\.)*?((?:\w+\.)?\w+)\s*$/.exec(lexed.code.slice(...range))
    return written(lexed, range) ?? (reference ? (constants.get(reference[1]) ?? null) : null)
  }
}

function minimalApis(sources, readPath, report) {
  const found = []
  /** Prefixes of the expression that ends just before the dot at `dot`; null for one that is not known. */
  function receiver(source, dot, depth = 0) {
    const { bare, lexed = source.lexed } = { bare: source.lexed.bare }
    const before = bare.slice(0, dot).trimEnd()
    if (depth > 8) return ['']
    if (before.endsWith(')')) {
      const open = opening(bare, before.length - 1)
      const call = /\.\s*(\w+)\s*(?:<[^>]*>)?\s*$/.exec(bare.slice(0, open))
      if (!call) return ['']
      const outer = receiver(source, call.index, depth + 1)
      const group = call[1] === 'MapGroup' ? argumentsAt(lexed, open)[0] : undefined
      const prefix = group ? readPath(lexed, group) : ''
      if (prefix === null) report(source, call.index, 'the path of this group is computed')
      return outer.map((p) => (p === null || prefix === null ? null : `${p}/${prefix}`))
    }
    const name = /(\w+)$/.exec(before)?.[1]
    return name ? variable(source, name, dot, depth + 1) : ['']
  }
  function variable(source, name, offset, depth) {
    const { bare } = source.lexed
    const method = enclosing(source.methods, offset)
    const definitions = [...bare.slice(0, offset).matchAll(new RegExp(`\\b(?:var|RouteGroupBuilder|IEndpointRouteBuilder)\\s+${name}\\s*=`, 'g'))].filter((m) => enclosing(source.methods, m.index) === method)
    const last = definitions.pop()
    if (last) return bare.slice(last.index, expressionEnd(bare, last.index)).includes('MapGroup') ? receiver(source, expressionEnd(bare, last.index), depth) : ['']
    if (!method) return ['']
    // A local function can use a variable of the code around it.
    if (!new RegExp(`\\b${name}\\b`).test(bare.slice(...method.parameters))) return depth > 8 ? [''] : variable(source, name, method.offset, depth + 1)
    const callers = sources.flatMap((caller) =>
      [...caller.lexed.bare.matchAll(new RegExp(`(\\.)?\\s*\\b${method.method}\\s*\\(`, 'g'))]
        .filter((m) => enclosing(caller.methods, m.index) !== method && !caller.methods.some((x) => x.offset <= m.index && m.index < x.open))
        .flatMap((m) => {
          const args = argumentsAt(caller.lexed, m.index + m[0].length - 1)
          if (args.length > 0) {
            const argument = caller.lexed.bare.slice(...args[0])
            if (/MapGroup/.test(argument)) return receiver(caller, args[0][1], depth)
            if (/^\s*\w+\s*$/.test(argument) && /^[A-Z]/.test(/(\w+)\s*$/.exec(caller.lexed.bare.slice(0, m.index))?.[1] ?? '')) return variable(caller, argument.trim(), m.index, depth + 1)
          }
          return m[1] && depth < 8 ? receiver(caller, m.index, depth) : ['']
        }),
    )
    return callers.length > 0 ? [...new Set(callers)] : ['']
  }
  for (const source of sources) {
    const { lexed, file } = source
    for (const m of lexed.bare.matchAll(/\.\s*Map(Get|Post|Put|Delete|Patch|Methods)\s*\(/g)) {
      const args = argumentsAt(lexed, m.index + m[0].length - 1)
      if (args.length < 2) continue
      const value = readPath(lexed, args[0])
      if (value === null) {
        report(source, m.index, 'the path of this route is computed')
        continue
      }
      const verbs = m[1] === 'Methods' ? lexed.strings.filter((s) => s.start >= args[1][0] && s.end <= args[1][1]).map((s) => s.value.toUpperCase()) : [m[1].toUpperCase()]
      for (const prefix of new Set(receiver(source, m.index))) if (prefix !== null) for (const verb of verbs) found.push({ method: verb, path: canonicalPath(prefix, value), file, offset: m.index })
    }
    for (const m of lexed.bare.matchAll(/\.\s*(MapControllerRoute|MapDefaultControllerRoute|MapHub|MapGrpcService|MapRazorPages|MapFallback)\b/g)) {
      report(source, m.index, `${m[1]}: these endpoints are not read from the text`)
    }
  }
  return found
}

function controllers(sources, readPath, report) {
  const found = []
  const types = new Map(sources.flatMap((source) => source.classes.map((type) => [type.name, { source, type }])))
  const attributesOf = ({ source, type }) =>
    attributesBefore(source.lexed, /(?:(?:public|internal|sealed|abstract|partial|static)\s+)*$/.exec(source.lexed.bare.slice(0, type.index)).index)
  const baseOf = ({ type }) => types.get(/:\s*(?:\w+\.)*(\w+)/.exec(type.header.replace(/\([^)]*\)/, ''))?.[1])
  /** Paths of the class, or of the nearest base class that has one. */
  const prefixesOf = (one, depth = 0) => {
    const own = attributesOf(one).filter((a) => a.name === 'Route' && a.args.length > 0).map((a) => readPath(one.source.lexed, a.args[0]))
    const base = own.length === 0 && depth < 8 ? baseOf(one) : undefined
    return base ? prefixesOf(base, depth + 1) : own
  }
  const isController = (one, depth = 0) => {
    const base = depth < 8 ? baseOf(one) : undefined
    return /Controller\b|ControllerBase\b/.test(one.type.header) || attributesOf(one).some((a) => a.name === 'ApiController') || (base !== undefined && isController(base, depth + 1))
  }

  for (const source of sources) {
    const { lexed, file } = source
    for (const type of source.classes) {
      const methods = source.methods.filter((m) => m.type === type).map((method) => ({ method, attributes: attributesBefore(lexed, method.offset) })).filter((m) => m.attributes.length > 0)
      if (methods.length === 0) continue
      const prefixes = prefixesOf({ source, type })
      for (const { method, attributes } of methods) {
        const named = ([start, end]) => /^\s*\w+\s*=(?!=)/.test(lexed.bare.slice(start, end))
        const pathOf = (a) => (a.args.length === 0 || named(a.args[0]) ? undefined : readPath(lexed, a.args[0]))
        const routes = attributes.filter((a) => a.name === 'Route').map(pathOf)
        const answers = attributes.flatMap((a) => {
          if (a.name === 'AcceptVerbs') return a.args.filter((arg) => !named(arg)).map((arg) => ({ verb: literalIn(lexed, arg)?.toUpperCase() ?? 'ANY' }))
          return a.name.startsWith('Http') ? [{ verb: a.name.slice(4).toUpperCase(), path: pathOf(a) }] : []
        })
        if (answers.length === 0 && routes.length > 0 && isController({ source, type })) answers.push({ verb: 'ANY' })
        for (const { verb, path } of answers) {
          for (const own of path !== undefined ? [path] : routes.length > 0 ? routes : ['']) {
            for (const prefix of /^~?\//.test(own ?? '') || prefixes.length === 0 ? [''] : prefixes) {
              if (own === null || prefix === null) {
                report(source, method.offset, 'the path of this route is computed')
                continue
              }
              const full = `${prefix}/${own.replace(/^~/, '')}`.replace(/\[controller\]/gi, type.name.replace(/Controller$/, '')).replace(/\[action\]/gi, method.method)
              found.push({ method: verb, path: canonicalPath(full), file, offset: method.offset })
            }
          }
        }
      }
    }
  }
  return found
}

/** FastEndpoints: one class per endpoint, with its verb and path in Configure(). */
function fastEndpoints(sources, readPath, report) {
  const found = []
  for (const source of sources) {
    const { lexed, file } = source
    for (const method of source.methods) {
      if (method.method !== 'Configure' || !/:\s*(?:\w+\.)*Endpoint(?:Without\w+)?\b/.test(method.type?.header ?? '')) continue
      const body = lexed.bare.slice(method.open, method.end)
      const calls = [...body.matchAll(/(?<![\w.])(Get|Post|Put|Delete|Patch|Verbs|Routes)\s*\(/g)].map((m) => ({ name: m[1], args: argumentsAt(lexed, method.open + m.index + m[0].length - 1) }))
      const verbs = calls.filter((c) => c.name === 'Verbs').flatMap((c) => c.args.map((arg) => /(\w+)\W*$/.exec(lexed.code.slice(...arg))?.[1].toUpperCase() ?? 'ANY'))
      const routes = calls.flatMap((c) => (c.name === 'Verbs' ? [] : c.args.map((arg) => ({ verbs: c.name === 'Routes' ? verbs : [c.name.toUpperCase()], path: readPath(lexed, arg) }))))
      if (routes.length === 0 || routes.some((r) => r.path === null) || /\bGroup\s*</.test(body)) {
        report(source, method.offset, 'the path of this endpoint is computed or comes from a group')
        continue
      }
      for (const r of routes) for (const verb of r.verbs) found.push({ method: verb, path: canonicalPath(r.path), file, offset: method.offset })
    }
  }
  return found
}

function messagesOf(source, parameters) {
  const { lexed } = source
  const found = []
  for (const m of lexed.bare.matchAll(/(?:\bnew\s+)?(?:\b(\w+)\s*\.\s*)?\b(\w+)\s*\(/g)) {
    const open = m.index + m[0].length - 1
    const isNew = m[0].startsWith('new')
    if ((isNew && /(?:Exception|Error)$/.test(m[2]) && m[2] !== 'ArgumentNullException') || (!isNew && (RESULT.test(m[2]) || /(?:Errors?|Problems?)$/.test(m[1] ?? '')))) {
      found.push(...directStrings(lexed, open + 1, closing(lexed.bare, open)))
    } else if (parameters.has(m[2])) {
      const argument = argumentsAt(lexed, open)[parameters.get(m[2])]
      if (argument) found.push(...directStrings(lexed, ...argument))
    }
  }
  // A status with its message: (409, "Order is closed")
  for (const m of lexed.bare.matchAll(/\(\s*[45]\d\d\s*,\s*(?=[$@]*")/g)) found.push(...lexed.strings.filter((s) => s.start === m.index + m[0].length))
  for (const m of lexed.bare.matchAll(/\b(?:error|message|ErrorMessage)\s*=\s*(?=[$@]*")/gi)) found.push(...lexed.strings.filter((s) => s.start === m.index + m[0].length))
  for (const m of lexed.bare.matchAll(/\b\w*(?:Messages|Errors)\w*\s*=\s*(?:new[^{;]*)?\{/g)) {
    const open = m.index + m[0].length - 1
    found.push(...directStrings(lexed, open + 1, closing(lexed.bare, open)))
  }
  return found
}

export function extractDotnet(files) {
  const unclear = []
  const items = []
  const sources = []
  for (const { file, text } of files) {
    if (file.endsWith('.sql')) {
      for (const t of tablesIn(text.replace(/--[^\n]*/g, (c) => ' '.repeat(c.length)))) items.push({ type: 'table', name: t.name, file, offset: t.offset })
      continue
    }
    const source = { file, lexed: lex(text, 'cs') }
    source.classes = classes(source.lexed)
    source.methods = methodsOf(source)
    sources.push(source)
  }
  const parameters = new Map([['AddModelError', 1]])
  for (const { methods, lexed } of sources) {
    for (const m of methods) {
      const at = argumentsAt(lexed, m.parameters[0]).findIndex(([a, b]) => /\bstring\??\s+\w*(?:message|msg)\b/i.test(lexed.bare.slice(a, b)))
      if (at !== -1) parameters.set(m.method, at)
    }
  }
  const readPath = pathReader(sources)
  const report = ({ file, lexed }, offset, why) => {
    const line = lineAt(lexed.text, offset)
    if (!unclear.some((u) => u.file === file && u.line === line)) unclear.push({ file, line, why })
  }
  for (const e of [minimalApis, controllers, fastEndpoints].flatMap((find) => find(sources, readPath, report))) items.push({ type: 'endpoint', name: `${e.method} ${e.path}`, file: e.file, offset: e.offset })
  for (const source of sources) {
    const { file, lexed } = source
    for (const m of [...source.methods, ...calculatedProperties(source)]) items.push({ type: 'function', name: m.name, file, offset: m.offset })
    for (const s of messagesOf(source, parameters)) items.push({ type: 'message', name: s.value, file, offset: s.start })
    // A default message in the signature of an error method: NotFound(string message = "Not found")
    for (const m of source.methods) {
      for (const [a, b] of argumentsAt(lexed, m.parameters[0])) {
        if (/\bstring\??\s+\w*(?:message|msg)\b/i.test(lexed.bare.slice(a, b))) for (const s of directStrings(lexed, a, b)) items.push({ type: 'message', name: s.value, file, offset: s.start })
      }
    }
    for (const s of lexed.strings) for (const t of tablesIn(s.value)) items.push({ type: 'table', name: t.name, file, offset: s.start })
    for (const m of lexed.bare.matchAll(/\bDbSet<[^>]+>\s+(\w+)/g)) items.push({ type: 'table', name: m[1], file, offset: m.index })
    for (const m of lexed.code.matchAll(/\bGetCollection<[^>]*>\s*\(\s*"([^"]+)"/g)) items.push({ type: 'table', name: m[1], file, offset: m.index })
    for (const c of source.classes) if (/:[^{]*\b(?:BackgroundService|IHostedService|IJob)\b/.test(c.header)) items.push({ type: 'job', name: c.name, file, offset: c.index })
    for (const m of lexed.bare.matchAll(/\bRecurringJob\s*\.\s*AddOrUpdate\b/g)) items.push({ type: 'job', name: 'RecurringJob', file, offset: m.index })
  }
  return { items, unclear, imports: null }
}
