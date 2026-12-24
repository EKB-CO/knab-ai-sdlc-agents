// Finds endpoints, functions, messages, tables and timers in JavaScript and TypeScript servers.
import path from 'node:path'

import { argumentsAt, canonicalPath, classes, closing, directStrings, enclosing, lex, lineAt, literalIn } from './_logic-text.mjs'

const METHODS = 'get|post|put|patch|delete|options|head|all'
const NOT_FUNCTIONS = new Set(['if', 'for', 'while', 'switch', 'catch', 'function', 'return', 'super', 'await', 'with', 'constructor'])
const CLIENTS = /^(?:axios|http|https|client|api|request|got|ky|superagent|supertest|fetcher|cache|redis|map|headers|params|config|res|req)$/i
const ARROW = String.raw`(?:async\s*)?(?:function\b|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)\s*(?::[^={}]+)?=>|[\w$]+\s*=>)`

const isTable = /\bcreate\s+table\s+(?:if\s+not\s+exists\s+)?((?:["\w]+\.)?["\w]+)/gi
export const tablesIn = (text) => [...text.matchAll(isTable)].map((m) => ({ name: m[1].replaceAll('"', '').split('.').pop(), offset: m.index }))

function functionsOf(source) {
  const { bare } = source.lexed
  const found = []
  const push = (name, offset, at) => {
    if (!NOT_FUNCTIONS.has(name) && !found.some((f) => f.offset === offset)) found.push({ name, offset, at })
  }
  // Type declarations hold signatures, not functions.
  const types = [...bare.matchAll(/\b(?:interface\s+\w+[^{;]*|type\s+\w+[^={;]*=\s*)\{/g)].map((m) => {
    const open = m.index + m[0].length - 1
    return { open, end: closing(bare, open) }
  })
  const inType = (offset) => enclosing(types, offset) !== null
  const all = (pattern, handle) => {
    for (const match of bare.matchAll(pattern)) if (!inType(match.index)) handle(match)
  }
  all(/\bfunction\s*\*?\s*([\w$]+)\s*(?:<[^>(]*>)?\(/g, (m) => push(m[1], m.index, m.index + m[0].length - 1))
  all(new RegExp(String.raw`\b(?:const|let|var)\s+([\w$]+)\s*(?::[^=;]+)?=\s*${ARROW}`, 'g'), (m) => push(m[1], m.index, m.index + m[0].length))
  all(new RegExp(String.raw`\bexports\.([\w$]+)\s*=\s*${ARROW}`, 'g'), (m) => push(m[1], m.index, m.index + m[0].length))
  all(new RegExp(String.raw`(?<=[{,]\s*)([\w$]+)\s*:\s*${ARROW}`, 'g'), (m) => push(m[1], m.index, m.index + m[0].length))
  all(/(?<=[{,]\s*)(?:async\s+)?\*?\s*([\w$]+)\s*\(/g, (m) => {
    const after = closing(bare, m.index + m[0].length - 1) + 1
    if (/^\s*(?::[^={}]+)?\{/.test(bare.slice(after, after + 200))) push(m[1], m.index, after)
  })
  for (const type of source.classes) {
    const member = /(?<=[{};)\n]\s*)(?:(?:public|private|protected|static|async|get|set|override|readonly)\s+)*(#?[\w$]+)\s*(?:<[^>(]*>)?\s*(\(|=\s*(?=(?:async\s*)?(?:\(|[\w$]+\s*=>)))/g
    member.lastIndex = type.open
    for (let m = member.exec(bare); m && m.index < type.end; m = member.exec(bare)) {
      if (enclosing(source.classes, m.index) !== type) continue
      let depth = 0
      for (let i = type.open + 1; i < m.index; i += 1) depth += bare[i] === '{' ? 1 : bare[i] === '}' ? -1 : 0
      if (depth !== 0) continue
      const open = m.index + m[0].length - 1
      const after = m[2] === '(' ? closing(bare, open) + 1 : open
      if (m[2] === '(' && !/^\s*(?::[^{;]+)?\{/.test(bare.slice(after, after + 300))) continue
      if (NOT_FUNCTIONS.has(m[1]) && m[1] !== 'constructor') continue
      const offset = m.index
      found.splice(0, found.length, ...found.filter((f) => f.offset !== offset))
      found.push({ name: `${type.name}.${m[1]}`, offset, at: after })
    }
  }
  return found.sort((a, b) => a.offset - b.offset)
}

const IMPORT = /\bimport\s+(?:type\s+)?([^'"`;]*?)\s*from\s*(['"])([^'"]+)\2|\b(?:const|let|var)\s+(\{[^}]*\}|[\w$]+)\s*=\s*(?:await\s+)?(?:require|import)\s*\(\s*(['"])([^'"]+)\5\s*\)|\bexport\s+(\*(?:\s+as\s+\w+)?|\{[^}]*\})\s*from\s*(['"])([^'"]+)\8/g

function importsOf(source, resolve) {
  const names = new Map()
  const reexports = []
  for (const m of source.lexed.code.matchAll(IMPORT)) {
    const file = resolve(m[3] ?? m[6] ?? m[9])
    if (!file) continue
    const list = (m[1] ?? m[4] ?? m[7]).replace(/[{}*]/g, ',').split(',').map((part) => part.trim()).filter(Boolean)
    if (m[7]) reexports.push({ file, names: list.map((part) => part.split(/\s+as\s+/).pop()), all: m[7].startsWith('*') })
    else for (const part of list) names.set(part.split(/\s+as\s+|\s*:\s*/).pop().replace(/^as\s+/, ''), file)
  }
  return { names, reexports, files: [...new Set([...names.values(), ...reexports.map((r) => r.file)])] }
}

function routing(sources, unclear) {
  const byFile = new Map(sources.map((s) => [s.file, s]))
  const mounts = []
  const routes = []

  const definition = (source, name, offset) => {
    const defs = source.routers.filter((r) => r.name === name)
    return defs.filter((r) => r.offset < offset).pop() ?? defs[0] ?? null
  }
  const followed = (file, name, depth = 0) => {
    const target = byFile.get(file)
    const via = depth < 5 && target?.imports.reexports.find((r) => r.names.includes(name) || r.all)
    return via ? followed(via.file, name, depth + 1) : file
  }

  for (const source of sources) {
    const { lexed, file } = source
    const report = (offset, why) => {
      const line = lineAt(lexed.text, offset)
      if (!unclear.some((u) => u.file === file && u.line === line)) unclear.push({ file, line, why })
    }
    for (const m of lexed.bare.matchAll(/([\w$]+)\s*\.\s*(use|register)\s*\(/g)) {
      const open = m.index + m[0].length - 1
      const args = argumentsAt(lexed, open)
      if (args.length === 0) continue
      const text = lexed.code.slice(open + 1, closing(lexed.bare, open))
      const literal = literalIn(lexed, args[0])
      if (literal === null && args.length > 1 && /^\s*(?:['"`].*[+]|[\w$.]+\s*\+|`[^`]*\$\{)/s.test(lexed.code.slice(...args[0]))) {
        report(m.index, 'the path of this mount is computed')
        continue
      }
      const prefix = m[2] === 'register' ? (/\bprefix\s*:\s*(['"`])([^'"`]*)\1/.exec(text)?.[2] ?? '') : (literal ?? '')
      const parent = { file, name: m[1], offset: m.index }
      for (const required of text.matchAll(/\b(?:require|import)\s*\(\s*(['"])([^'"]+)\1\s*\)/g)) {
        const target = source.resolve(required[2])
        if (target) mounts.push({ parent, prefix, target })
      }
      for (const [start, end] of args) {
        for (const word of lexed.bare.slice(start, end).matchAll(/(?<![.\w$])[\w$]+/g)) {
          const imported = source.imports.names.get(word[0])
          const local = definition(source, word[0], m.index)
          if (imported) mounts.push({ parent, prefix, target: followed(imported, word[0]) })
          else if (local && word[0] !== m[1]) mounts.push({ parent, prefix, target: file, router: local })
        }
      }
    }

    const route = (receiver, method, value, offset) =>
      routes.push({ file, offset, parent: { file, name: receiver, offset }, method: method === 'all' ? 'ANY' : method.toUpperCase(), path: value })
    const isRouter = (name, offset) => definition(source, name, offset) !== null || /^(?:app|router|server|fastify|r)$/.test(name)
    for (const m of lexed.bare.matchAll(new RegExp(String.raw`([\w$]+)\s*\.\s*(${METHODS})\s*(?:<[^>(]*>)?\(`, 'g'))) {
      const args = argumentsAt(lexed, m.index + m[0].length - 1)
      if (args.length < 2 || (!isRouter(m[1], m.index) && CLIENTS.test(m[1]))) continue
      const first = lexed.code.slice(...args[0]).trim()
      const list = first.startsWith('[') ? directStrings(lexed, args[0][0] + lexed.code.slice(...args[0]).indexOf('[') + 1, args[0][1]).map((s) => s.value) : [literalIn(lexed, args[0])]
      if (list.length > 0 && list.every((value) => value !== null && !value.includes('{}'))) {
        for (const value of list) if (value === '' || value.startsWith('/')) route(m[1], m[2], value, m.index)
      } else if (isRouter(m[1], m.index)) report(m.index, 'the path of this route is computed')
    }
    for (const m of lexed.bare.matchAll(/([\w$]+)\s*\.\s*route\s*\(/g)) {
      const open = m.index + m[0].length - 1
      const args = argumentsAt(lexed, open)
      const value = args.length === 1 ? literalIn(lexed, args[0]) : null
      if (value !== null) {
        let at = closing(lexed.bare, open) + 1
        for (;;) {
          const chained = new RegExp(String.raw`^\s*\.\s*(${METHODS})\s*\(`).exec(lexed.bare.slice(at, at + 200))
          if (!chained) break
          route(m[1], chained[1], value, m.index)
          at = closing(lexed.bare, at + chained[0].length - 1) + 1
        }
      } else if (args.length === 1) {
        const text = lexed.code.slice(...args[0])
        const url = /\b(?:url|path)\s*:\s*(['"`])([^'"`]*)\1/.exec(text)
        const methods = /\bmethod\s*:\s*(\[[^\]]*\]|['"`]\w+['"`])/.exec(text)
        if (url && methods) for (const method of methods[1].matchAll(/\w+/g)) route(m[1], method[0].toLowerCase(), url[2], m.index)
        else if (/^\s*\{/.test(text) || isRouter(m[1], m.index)) report(m.index, 'the path of this route is computed')
      }
    }
    for (const type of source.classes) {
      const before = lexed.code.slice(0, type.index)
      const decorator = /@(?:Json)?Controller\s*\(\s*(?:(['"`])([^'"`]*)\1|\{[^}]*\bpath\s*:\s*(['"`])([^'"`]*)\3[^}]*\}|)[^()]*\)(?:\s*@\w+(?:\((?:[^()]|\([^()]*\))*\))?)*\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?$/.exec(before)
      if (!decorator) continue
      const base = decorator[2] ?? decorator[4] ?? ''
      for (const m of lexed.code.slice(type.open, type.end).matchAll(/@(Get|Post|Put|Patch|Delete|All)\s*\(\s*(?:(['"`])([^'"`]*)\2)?/g)) {
        routes.push({ file, offset: type.open + m.index, method: m[1] === 'All' ? 'ANY' : m[1].toUpperCase(), path: canonicalPath(base, m[3] ?? ''), global: true })
      }
    }
    for (const m of lexed.code.matchAll(/\brequire\s*\(\s*(?!['"])[^)]/g)) report(m.index, 'a module is loaded by a computed name')
  }

  const globalPrefix = sources.map((s) => /\.setGlobalPrefix\s*\(\s*(['"`])([^'"`]*)\1/.exec(s.lexed.code)?.[2]).find(Boolean) ?? ''
  const prefixes = ({ file, name, offset }, seen = new Set()) => {
    const router = definition(byFile.get(file), name, offset)
    const key = `${file}|${router ? router.offset : ''}`
    if (seen.has(key)) return []
    const next = new Set([...seen, key])
    const local = router ? mounts.filter((m) => m.router === router) : []
    const used = local.length > 0 ? local : mounts.filter((m) => m.target === file && !m.router && m.parent.file !== file)
    if (used.length === 0) return ['']
    return [...new Set(used.flatMap((m) => prefixes(m.parent, next).map((p) => `${p}/${m.prefix}`)))]
  }
  return routes.flatMap((r) =>
    (r.global ? [globalPrefix] : prefixes(r.parent)).map((prefix) => ({ file: r.file, offset: r.offset, method: r.method, path: canonicalPath(prefix, r.path) })),
  )
}

function messagesOf(source, factories, parameters) {
  const { lexed } = source
  const found = []
  const take = (strings) => found.push(...strings)
  for (const m of lexed.bare.matchAll(/(?<![\w$])([\w$]+)\s*\(/g)) {
    const open = m.index + m[0].length - 1
    const isNew = /\bnew\s+(?:[\w$]+\.)*$/.test(lexed.bare.slice(Math.max(0, m.index - 60), m.index))
    if ((isNew && /(?:Error|Exception)$/.test(m[1])) || factories.has(m[1])) take(directStrings(lexed, open + 1, closing(lexed.bare, open)))
    else if (parameters.has(m[1])) {
      const argument = argumentsAt(lexed, open)[parameters.get(m[1])]
      if (argument) take(directStrings(lexed, ...argument))
    }
  }
  for (const f of source.functions) {
    // A default message in the signature of a factory: (m = 'Not found') => new HttpError(404, m)
    if (factories.has(f.name)) take(lexed.strings.filter((s) => s.start > f.offset && s.end <= f.at))
  }
  for (const m of lexed.bare.matchAll(/\b(?:error|message|msg)\s*:\s*(?=['"`])/gi)) {
    take(lexed.strings.filter((s) => s.start === m.index + m[0].length))
  }
  for (const m of lexed.bare.matchAll(/\b(?:const|let|var)\s+\w*(?:MESSAGE|ERROR)\w*\s*(?::[^=]+)?=\s*(?:Object\.freeze\()?\{/gi)) {
    const open = m.index + m[0].length - 1
    take(directStrings(lexed, open + 1, closing(lexed.bare, open)).filter((s) => !/^\s*:/.test(lexed.bare.slice(s.end))))
  }
  for (const m of lexed.code.matchAll(/\bstatus\s*\(\s*[45]\d\d\s*\)\s*\.\s*(?:send|end|json|type)\s*\(/g)) {
    const open = m.index + m[0].length - 1
    take(directStrings(lexed, open + 1, closing(lexed.bare, open)))
  }
  if (/['"](?:zod|yup|joi|@hapi\/joi)['"]/.test(lexed.code)) {
    for (const m of lexed.bare.matchAll(/\.\s*(?:min|max|length|email|regex|refine|nonempty|required|matches|positive|nonnegative|int|url|uuid|datetime|string|number)\s*\(/g)) {
      const open = m.index + m[0].length - 1
      take(directStrings(lexed, open + 1, closing(lexed.bare, open)).filter((s) => s.value.includes(' ')))
    }
  }
  return found
}

export function extractNode(files, { exists }) {
  const unclear = []
  const items = []
  const scripts = []
  for (const { file, text } of files) {
    if (file.endsWith('.sql')) {
      for (const t of tablesIn(text.replace(/--[^\n]*/g, (c) => ' '.repeat(c.length)))) items.push({ type: 'table', name: t.name, file, offset: t.offset, text })
      continue
    }
    const source = { file, lexed: lex(text, 'js') }
    source.classes = classes(source.lexed, 'class')
    source.functions = functionsOf(source)
    source.resolve = (specifier) => {
      const bases = specifier.startsWith('.') ? [path.posix.join(path.posix.dirname(file), specifier)] : /^(?:@\/|~\/|src\/)/.test(specifier) ? [specifier.replace(/^(?:@|~)\//, ''), specifier.replace(/^(?:@|~)\//, 'src/')] : []
      for (const base of bases) {
        const stem = base.replace(/\.[cm]?js$/, '')
        for (const one of [base, ...['.js', '.ts', '.mjs', '.cjs', '.mts', '.cts', '/index.js', '/index.ts', '/index.mjs'].flatMap((x) => [stem + x, base + x])]) if (exists(one)) return one
      }
      return null
    }
    source.imports = importsOf(source, source.resolve)
    source.routers = [
      ...source.lexed.code.matchAll(/\b(?:const|let|var)\s+([\w$]+)\s*(?::[^=;]+)?=\s*(?:await\s+)?(?:express\s*\(|(?:[\w$]+\.)?Router\s*\(|require\s*\(\s*['"](?:express|fastify)['"]\s*\)\s*(?:\.\s*Router\s*)?\(|[Ff]astify\s*\(|new\s+(?:Hono|Koa\w*|Router|Elysia)\b)/g),
    ].map((m) => ({ name: m[1], offset: m.index }))
    scripts.push(source)
  }

  const factories = new Set()
  const parameters = new Map()
  for (const source of scripts) {
    for (const f of source.functions) {
      const name = f.name.split('.').pop()
      const head = source.lexed.bare.slice(f.at, f.at + 200)
      const arrow = /^\s*(?:\{\s*return\s+)?new\s+[\w$.]*(?:Error|Exception)\s*\(/.test(head)
      const block = /^[^{]*\{[^{}]*\breturn\s+(?:new\s+[\w$.]*(?:Error|Exception)\s*\()/.test(source.lexed.bare.slice(f.at, f.at + 300))
      if ((arrow || block) && !/\bthrow\b/.test(head.split('\n').slice(0, 3).join('\n'))) factories.add(name)
      const open = source.lexed.bare.indexOf('(', f.offset)
      if (open !== -1 && name !== 'constructor') {
        const at = argumentsAt(source.lexed, open).findIndex(([a, b]) => /^\s*\w*(?:message|msg)\b/i.test(source.lexed.bare.slice(a, b)))
        if (at !== -1 && open < f.at + 1) parameters.set(name, at)
      }
    }
  }

  for (const r of routing(scripts, unclear)) items.push({ type: 'endpoint', name: `${r.method} ${r.path}`, ...r })
  for (const source of scripts) {
    const { file, lexed } = source
    for (const f of source.functions) items.push({ type: 'function', name: f.name, file, offset: f.offset })
    for (const s of messagesOf(source, factories, parameters)) items.push({ type: 'message', name: s.value, file, offset: s.start })
    for (const s of lexed.strings) for (const t of tablesIn(s.value)) items.push({ type: 'table', name: t.name, file, offset: s.start })
    for (const m of lexed.bare.matchAll(/\bsetInterval\s*\(|\bcron\w*\.schedule\s*\(|\bschedule\.scheduleJob\s*\(|\bnew\s+(?:CronJob|Cron|Worker)\s*\(|@(?:Cron|Interval)\s*\(/g)) {
      const open = m.index + m[0].length - 1
      const called = m[0].startsWith('@')
        ? /\)\s*(?:async\s+)?([\w$]+)\s*\(/.exec(lexed.bare.slice(closing(lexed.bare, open)))
        : /([\w$]+)\s*\(/.exec(lexed.bare.slice(open + 1, closing(lexed.bare, open)))
      items.push({ type: 'job', name: called?.[1] ?? 'timer', file, offset: m.index })
    }
  }
  return { items, unclear, imports: new Map(scripts.map((s) => [s.file, s.imports.files])) }
}
