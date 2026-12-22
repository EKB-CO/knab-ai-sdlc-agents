// Finds endpoints, methods, messages, tables and background services in C#.
import { argumentsAt, canonicalPath, classes, closing, directStrings, enclosing, lex, literalIn, opening, lineAt } from './_logic-text.mjs'
import { tablesIn } from './_logic-node.mjs'

const METHOD =
  /(?<=^|[;{}\]>)]\s*|\n\s*)((?:(?:public|private|protected|internal|static|async|override|virtual|sealed|partial|new|unsafe)\s+)+)((?!class\b|record\b|struct\b|interface\b|enum\b|delegate\b|new\b|return\b|const\b|readonly\b)[\w<>?,.[\]() ]+?)\s+(\w+)\s*(?:<[^>()]*>)?\s*\(/g
const RESULT = /^(?:BadRequest|NotFound|Conflict|Problem|ValidationProblem|Unauthorized|UnprocessableEntity|WithMessage)$/

function methodsOf(source) {
  const { bare } = source.lexed
  const found = []
  for (const m of bare.matchAll(METHOD)) {
    const open = m.index + m[0].length - 1
    const after = closing(bare, open) + 1
    const body = /^\s*(?:where\s[^{;=]*)?(\{|=>)/.exec(bare.slice(after, after + 500))
    if (!body) continue
    const start = after + body[0].length - body[1].length
    const end = body[1] === '{' ? closing(bare, start) : expressionEnd(bare, start)
    const type = enclosing(source.classes, m.index)
    found.push({ name: type ? `${type.name}.${m[3]}` : m[3], method: m[3], offset: m.index, parameters: [open, after - 1], open: start, end, type })
  }
  return found
}

function expressionEnd(bare, from) {
  for (let i = from; i < bare.length; i += 1) {
    if ('([{'.includes(bare[i])) i = closing(bare, i)
    else if (bare[i] === ';') return i
  }
  return bare.length
}

/** Attributes written directly before `offset`. */
function attributesBefore(lexed, offset) {
  let at = offset
  for (;;) {
    const trimmed = lexed.bare.slice(0, at).trimEnd()
    if (!trimmed.endsWith(']')) return lexed.code.slice(at, offset)
    at = opening(lexed.bare, trimmed.length - 1)
    if (at < 0) return ''
  }
}

function minimalApis(sources, unclear) {
  const found = []
  /** Prefixes of the expression that ends just before the dot at `dot`. */
  function receiver(source, dot, depth = 0) {
    const { bare, lexed = source.lexed } = { bare: source.lexed.bare }
    const before = bare.slice(0, dot).trimEnd()
    if (depth > 8) return ['']
    if (before.endsWith(')')) {
      const open = opening(bare, before.length - 1)
      const call = /\.\s*(\w+)\s*(?:<[^>]*>)?\s*$/.exec(bare.slice(0, open))
      if (!call) return ['']
      const outer = receiver(source, call.index, depth + 1)
      const prefix = call[1] === 'MapGroup' ? (literalIn(lexed, argumentsAt(lexed, open)[0] ?? [0, 0]) ?? '') : ''
      return outer.map((p) => `${p}/${prefix}`)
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
      const value = literalIn(lexed, args[0])
      if (value === null) {
        unclear.push({ file, line: lineAt(lexed.text, m.index), why: 'the path of this route is computed' })
        continue
      }
      const verbs = m[1] === 'Methods' ? lexed.strings.filter((s) => s.start >= args[1][0] && s.end <= args[1][1]).map((s) => s.value.toUpperCase()) : [m[1].toUpperCase()]
      for (const prefix of new Set(receiver(source, m.index))) for (const verb of verbs) found.push({ method: verb, path: canonicalPath(prefix, value), file, offset: m.index })
    }
    for (const m of lexed.bare.matchAll(/\.\s*(MapControllerRoute|MapDefaultControllerRoute|MapHub|MapGrpcService|MapRazorPages)\b/g)) {
      unclear.push({ file, line: lineAt(lexed.text, m.index), why: `${m[1]}: these endpoints are not read from the text` })
    }
  }
  return found
}

function controllers(source) {
  const found = []
  for (const type of source.classes) {
    const start = /(?:(?:public|internal|sealed|abstract|partial|static)\s+)*$/.exec(source.lexed.bare.slice(0, type.index)).index
    const base = [...attributesBefore(source.lexed, start).matchAll(/\bRoute\s*\(\s*"([^"]*)"/g)].map((m) => m[1])
    for (const method of source.methods.filter((m) => m.type === type)) {
      const attributes = attributesBefore(source.lexed, method.offset)
      const verbs = [...attributes.matchAll(/\bHttp(Get|Post|Put|Delete|Patch|Head|Options)\b\s*(?:\(\s*(?:template\s*:\s*)?"([^"]*)")?/g)]
      const extra = /\bRoute\s*\(\s*"([^"]*)"/.exec(attributes)?.[1]
      for (const verb of verbs) {
        const own = verb[2] ?? extra ?? ''
        const absolute = /^~?\//.test(own)
        for (const prefix of absolute || base.length === 0 ? [''] : base) {
          const full = `${prefix}/${own.replace(/^~/, '')}`.replace(/\[controller\]/gi, type.name.replace(/Controller$/, '')).replace(/\[action\]/gi, method.method)
          found.push({ method: verb[1].toUpperCase(), path: canonicalPath(full), file: source.file, offset: method.offset })
        }
      }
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
  const parameters = new Map()
  for (const { methods, lexed } of sources) {
    for (const m of methods) {
      const at = argumentsAt(lexed, m.parameters[0]).findIndex(([a, b]) => /\bstring\??\s+\w*(?:message|msg)\b/i.test(lexed.bare.slice(a, b)))
      if (at !== -1) parameters.set(m.method, at)
    }
  }
  for (const e of [...minimalApis(sources, unclear), ...sources.flatMap(controllers)]) items.push({ type: 'endpoint', name: `${e.method} ${e.path}`, file: e.file, offset: e.offset })
  for (const source of sources) {
    const { file, lexed } = source
    for (const m of source.methods) items.push({ type: 'function', name: m.name, file, offset: m.offset })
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
