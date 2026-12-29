#!/usr/bin/env node
// The logic ledger of a backend slice: what the source contains and where each part went. No dependencies.
//
//   node logic-ledger.mjs measure <source dir> --kind <kind> [--profile conversion.profile.yaml]
//   node logic-ledger.mjs refresh <slice dir>                 read the source again, keep what was filled in
//   node logic-ledger.mjs update  <slice dir> <patch.json>    fill in units, targets, proof, exclusions and rules
//   node logic-ledger.mjs check   <slice dir> --stage discovery|oracle|plan|convert|final-verify
//   node logic-ledger.mjs summary <slice dir>
//
// The items are read from the source text, not chosen by a model. See references/logic-ledger.md.
// Exit codes: 0 ok, 1 bad usage or input, 3 problems found.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { extractAppian } from './_logic-appian.mjs'
import { extractDotnet } from './_logic-dotnet.mjs'
import { extractNode } from './_logic-node.mjs'
import { canonicalPath, classes, closing, lex, lineAt } from './_logic-text.mjs'
import { isBusinessFolder } from './_source-folders.mjs'

const SOURCES = {
  'node-spring': { read: extractNode, files: /(?<!\.d)\.(?:[cm]?[jt]s|sql)$/, ignore: /\.config\.[cm]?[jt]s$|(?:^|\/)\.[^/]+$/ },
  'dotnet-spring': { read: extractDotnet, files: /\.(?:cs|sql)$/, ignore: /(?:^|\/)(?:bin|obj)\/|\.(?:g|designer|generated)\.cs$|AssemblyInfo\.cs$/i },
  'appian-spring': { read: extractAppian, files: /\.(?:xml|xsd|sql)$/, ignore: /^$/ },
}
const NEVER = new Set(['node_modules', 'dist'])
const TESTS = /(?:^|\/)(?:tests?|__tests__|__mocks__|e2e|[\w.]+\.Tests?)\/|\.(?:test|spec)\.[cm]?[jt]s$/
// A class can be called BloodTest: only a test framework makes it a test.
const CS_TEST = /\[(?:[^\]"]*,)?\s*(?:Fact|Theory|Test|TestCase|TestMethod|TestClass|TestFixture|SetUp|SetUpFixture)\b|\busing\s+(?:static\s+)?(?:Xunit|NUnit|TUnit|Microsoft\.VisualStudio\.TestTools)\b/
const isTest = ({ file, text }) => TESTS.test(file) || (/Tests?\.cs$/.test(file) && CS_TEST.test(text))
export const LEDGER_STAGES = ['discovery', 'oracle', 'plan', 'convert', 'final-verify']
const FIELDS = new Set(['unit', 'excluded', 'target', 'proof', 'not_recorded', 'note'])
const EXCLUSIONS = ['framework', 'startup', 'tooling', 'unused']
const NEEDS_TARGET = new Set(['function', 'job', 'rule', 'integration', 'step', 'constant', 'datatype', 'file'])
const NEEDS_PROOF = new Set(['function', 'job', 'rule', 'integration', 'step'])
const NEVER_EXCLUDED = new Set(['endpoint', 'job', 'rule'])
const DEFAULT_LIMITS = { endpoints: 60, source_lines: 8000 }

const readJson = (file) => JSON.parse(fs.readFileSync(file, 'utf8'))
const words = (name) => name.split(/[./]/).pop()

function walk(root, skip = [], dir = '', found = []) {
  const entries = fs.readdirSync(path.join(root, dir), { withFileTypes: true })
  const reports = !isBusinessFolder(root, dir, entries.map((entry) => entry.name))
  for (const entry of entries) {
    const rel = dir ? `${dir}/${entry.name}` : entry.name
    if (entry.isDirectory()) {
      if (!NEVER.has(entry.name) && !(reports && entry.name === 'coverage') && !entry.name.startsWith('.') && !skip.includes(rel)) walk(root, skip, rel, found)
    } else if (entry.isFile()) found.push(rel)
  }
  return found.sort()
}

/**
 * Everything in the source that must arrive in the target. `scope` limits it to a part of the application: its files and
 * what they use from others, or only its files with `own`, when other slices answer for the rest.
 */
export function extract(root, { kind, scope = [], own = false, ignore = [], handoff = [] }) {
  const language = SOURCES[kind]
  if (!language) throw new Error(`the logic ledger supports ${Object.keys(SOURCES).join(', ')}, not ${kind}`)
  const all = walk(root, ignore).filter((file) => language.files.test(file) && !language.ignore.test(file))
  const everyFile = all.map((file) => ({ file, text: fs.readFileSync(path.join(root, file), 'utf8') }))
  const ignored = everyFile.filter(isTest).map(({ file }) => ({ file, why: 'test' }))
  const files = everyFile.filter((one) => !isTest(one))
  const texts = new Map(files.map((f) => [f.file, f.text]))
  const read = language.read(files, { exists: (file) => texts.has(file) })
  ignored.push(...(read.ignored ?? []))

  // Files of the other side are left out, unless they answer requests.
  const serves = new Set(read.items.filter((i) => i.type === 'endpoint').map((i) => i.file))
  const other = new Set(handoff.filter((file) => texts.has(file) && !serves.has(file)))
  for (const file of other) ignored.push({ file, why: 'listed in handoff.json' })

  let raw = read.items.filter((i) => !other.has(i.file) && (i.type !== 'message' || (i.name.replaceAll('{}', '').match(/\p{L}/gu) ?? []).length >= 3))
  let unclear = read.unclear.filter((u) => !other.has(u.file))
  for (const { file, text } of files) {
    const silent = text.trim() !== '' && !other.has(file) && ![...raw, ...unclear, ...ignored].some((x) => x.file === file)
    if (silent) raw.push({ type: 'file', name: file, file, offset: 0 })
  }
  if (scope.length > 0) {
    const inScope = scopeFiles(scope, files.map((f) => f.file))
    if (inScope.size === 0) throw new Error(`no source file matches the scope (${scope.join(', ')}): name files or folders`)
    raw = own ? raw.filter((i) => inScope.has(i.file)) : reachable(raw, inScope, texts, read.imports)
    unclear = unclear.filter((u) => inScope.has(u.file))
  }

  const seen = new Map()
  const items = []
  for (const item of raw.sort((a, b) => (a.file < b.file ? -1 : a.file > b.file ? 1 : a.offset - b.offset))) {
    const global = ['endpoint', 'table', 'file'].includes(item.type) || (kind === 'appian-spring' && item.type !== 'message')
    const base = `${item.type}:${global ? '' : `${item.file}#`}${item.name}`
    const count = (seen.get(base) ?? 0) + 1
    seen.set(base, count)
    // The same route, table or message twice is one thing to convert; the same function name twice is two.
    if (count > 1 && ['endpoint', 'table', 'message'].includes(item.type)) continue
    items.push({ id: count > 1 ? `${base}~${count}` : base, type: item.type, name: item.name, file: item.file, line: lineAt(texts.get(item.file), item.offset) })
  }
  const lines = files.filter((f) => !other.has(f.file)).reduce((sum, f) => sum + f.text.split('\n').filter((l) => l.trim() !== '').length, 0)
  return { items, unclear, ignored, files: files.length - other.size, source_lines: lines }
}

function scopeFiles(scope, files) {
  const entries = scope.map((entry) => String(entry).replace(/^\.\//, '').replace(/\/$/, ''))
  return new Set(files.filter((file) => entries.some((entry) => file === entry || file.startsWith(`${entry}/`) || entry.endsWith(`/${file}`))))
}

/** Items of the files in scope, plus the functions they use from other files, with the messages inside those. */
function reachable(raw, inScope, texts, imports) {
  const near = new Set(inScope)
  if (imports) {
    const queue = [...inScope]
    while (queue.length > 0) for (const next of imports.get(queue.pop()) ?? []) if (!near.has(next)) near.add(next) && queue.push(next)
  }
  const functions = raw.filter((i) => i.type === 'function').sort((a, b) => a.offset - b.offset)
  const bodyOf = (item) => {
    const next = functions.find((f) => f.file === item.file && f.offset > item.offset)
    return [item.offset, next ? next.offset : texts.get(item.file).length]
  }
  const included = new Set(raw.filter((i) => inScope.has(i.file)))
  const used = [...inScope].map((file) => texts.get(file))
  for (let i = 0; i < used.length; i += 1) {
    for (const f of functions) {
      if (included.has(f) || (imports && !near.has(f.file)) || !new RegExp(`\\b${words(f.name).replace(/\W/g, '\\$&')}\\b`).test(used[i])) continue
      included.add(f)
      const [from, to] = bodyOf(f)
      used.push(texts.get(f.file).slice(from + 1, to))
      for (const m of raw) if (m.type === 'message' && m.file === f.file && m.offset >= from && m.offset < to) included.add(m)
    }
  }
  const everything = used.join('\n')
  for (const t of raw) if (['table', 'constant', 'datatype'].includes(t.type) && new RegExp(`\\b${t.name}\\b`).test(everything)) included.add(t)
  return raw.filter((i) => included.has(i))
}

// --- the slice --------------------------------------------------------------------

function open(dir) {
  const run = readJson(path.join(dir, 'run.json'))
  const root = path.resolve(dir, '..', '..')
  const source = path.resolve(root, run.source?.repo_root ?? '.', run.source?.path ?? '')
  const target = run.target?.path ? path.resolve(root, run.target.path) : null
  const mode = run.source?.mode ?? ((run.source?.scope ?? []).length > 0 ? 'part' : 'app')
  return { dir, run, root, source, target, mode }
}

function extractSlice(slice) {
  const { run, source, target, dir, mode } = slice
  if (!fs.existsSync(source)) throw new Error(`source folder ${source} does not exist`)
  const inside = target ? path.relative(source, target).split(path.sep).join('/') : ''
  const handoffFile = path.join(dir, 'handoff.json')
  const prefix = path.relative(slice.root, source).split(path.sep).join('/')
  const handoff = fs.existsSync(handoffFile)
    ? (readJson(handoffFile).files ?? []).map((f) => String(f.path ?? f)).map((f) => (prefix && f.startsWith(`${prefix}/`) ? f.slice(prefix.length + 1) : f))
    : []
  return extract(source, { kind: run.kind, scope: mode === 'part' ? (run.source.scope ?? []) : [], own: Boolean(run.app), ignore: inside && !inside.startsWith('..') ? [inside] : [], handoff })
}

const ledgerFile = (dir) => path.join(dir, 'ledger.json')
const save = (dir, ledger) => fs.writeFileSync(ledgerFile(dir), JSON.stringify(ledger, null, 1) + '\n')

export function refresh(dir) {
  const slice = open(dir)
  const fresh = extractSlice(slice)
  const old = fs.existsSync(ledgerFile(dir)) ? readJson(ledgerFile(dir)) : { items: [], reviewed: {} }
  const known = new Map(old.items.map((i) => [i.id, i]))
  const items = [...fresh.items.map((i) => ({ ...known.get(i.id), ...i })), ...old.items.filter((i) => i.type === 'rule')]
  const ids = new Set(items.map((i) => i.id))
  const ledger = { schema: 1, slice: slice.run.slice, mode: slice.mode, items, unclear: fresh.unclear, ignored: fresh.ignored, reviewed: old.reviewed ?? {} }
  save(dir, ledger)
  return { ledger, dropped: old.items.filter((i) => !ids.has(i.id)).map((i) => i.id) }
}

export function update(dir, patch) {
  const slice = open(dir)
  const ledger = readJson(ledgerFile(dir))
  const byId = new Map(ledger.items.map((i) => [i.id, i]))
  const fill = (item, fields) => {
    for (const [field, value] of Object.entries(fields)) {
      if (!FIELDS.has(field)) throw new Error(`${item.id}: unknown field ${field} (use ${[...FIELDS].join(', ')})`)
      if (['target', 'proof'].includes(field) && !(Array.isArray(value) && value.every((v) => typeof v === 'string'))) throw new Error(`${item.id}: ${field} must be a list of texts`)
      if (value === null) delete item[field]
      else item[field] = value
    }
  }
  for (const [id, fields] of Object.entries(patch.items ?? {})) {
    if (!byId.has(id)) throw new Error(`unknown item ${id}`)
    fill(byId.get(id), fields)
  }
  for (const { name, file, line, ...fields } of patch.rules ?? []) {
    const place = path.join(slice.source, String(file))
    if (!name || !fs.existsSync(place) || !Number.isInteger(line) || line < 1 || line > fs.readFileSync(place, 'utf8').split('\n').length) {
      throw new Error(`rule ${name}: needs a name and an existing file and line, not ${file}:${line}`)
    }
    const id = `rule:${file}#${name}`
    const rule = byId.get(id) ?? { id, type: 'rule', name, file, line }
    rule.line = line
    fill(rule, fields)
    if (!byId.has(id)) ledger.items.push(rule)
    byId.set(id, rule)
  }
  for (const [file, note] of Object.entries(patch.reviewed ?? {})) ledger.reviewed[file] = String(note)
  save(dir, ledger)
  return ledger
}

// --- evidence ---------------------------------------------------------------------

function* jsonFiles(dir) {
  if (!fs.existsSync(dir)) return
  const entries = fs.readdirSync(dir, { withFileTypes: true })
  if (entries.some((e) => e.name === 'package.json' || e.name.endsWith('.csproj'))) return // a working copy of the source
  for (const entry of entries) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      if (entry.name !== 'node_modules' && entry.name !== 'worktree') yield* jsonFiles(full)
    } else if (entry.name.endsWith('.json')) yield full
  }
}

/** Requests, answers and names of what the oracle recorded. */
function recordings(dir) {
  const oracle = path.join(dir, 'oracle')
  const requests = []
  const answers = []
  const names = new Set()
  const strings = (value) => {
    if (typeof value === 'string') answers.push(value)
    else if (Array.isArray(value)) value.forEach(strings)
    else if (value && typeof value === 'object') {
      for (const [key, inner] of Object.entries(value)) {
        answers.push(key)
        strings(inner)
      }
    }
  }
  const request = (one) => one?.method && one?.path && requests.push(`${one.method} ${one.path}`)
  for (const file of jsonFiles(oracle)) {
    const rel = path.relative(oracle, file).split(path.sep).join('/')
    let data
    try {
      data = readJson(file)
    } catch {
      continue
    }
    if (rel.startsWith('scenarios/')) {
      const name = path.basename(file, '.json')
      names.add(name)
      for (const [index, step] of (data.steps ?? []).entries()) {
        names.add(`${name}/${String(index + 1).padStart(3, '0')}`)
        for (const one of step.parallel ?? [step]) request(one)
      }
    } else if (Array.isArray(data.exchanges)) {
      for (const exchange of data.exchanges) {
        names.add(exchange.id)
        request(exchange.request)
        strings(exchange.response)
      }
    } else if (typeof data.request === 'string') {
      requests.push(data.request)
      const { request: _request, note: _note, tag: _tag, ...answer } = data
      strings(answer)
    }
  }
  return { requests, answers: answers.join('\n'), names }
}

function readAll(root, test) {
  if (!root || !fs.existsSync(root)) return []
  return walk(root, ['build', '.gradle', 'bin']).filter((f) => test.test(f)).map((file) => ({ file, text: fs.readFileSync(path.join(root, file), 'utf8') }))
}

/** `METHOD /path/{}` of every controller method, in lower case. */
function javaMappings(files) {
  const found = new Set()
  const context = files.filter((f) => /application[\w-]*\.(?:ya?ml|properties)$/.test(f.file)).map((f) => /context-path\s*[:=]\s*(\/\S+)/.exec(f.text)?.[1]).find(Boolean) ?? ''
  for (const { file, text } of files) {
    if (!file.endsWith('.java') || !/Mapping\b/.test(text)) continue
    const lexed = lex(text, 'java')
    const [type] = classes(lexed, 'class|interface')
    if (!type) continue
    let bases = ['']
    for (const m of lexed.bare.matchAll(/@(?:[\w.]+\.)?(Get|Post|Put|Patch|Delete|Request)Mapping\b\s*(\()?/g)) {
      const open = m[2] ? m.index + m[0].length - 1 : -1
      const end = open === -1 ? 0 : closing(lexed.bare, open)
      const text = open === -1 ? '' : lexed.bare.slice(open, end)
      const other = [...text.matchAll(/\b(?:produces|consumes|headers|params|name)\s*=\s*(?:\{[^}]*\}|[^,)]*)/g)].map((x) => [open + x.index, open + x.index + x[0].length])
      const paths = open === -1 ? [] : lexed.strings.filter((s) => s.start > open && s.end <= end && !other.some(([a, b]) => s.start >= a && s.start < b)).map((s) => s.value)
      if (m.index < type.index) {
        bases = paths.length > 0 ? paths : ['']
        continue
      }
      const verbs = m[1] === 'Request' ? [...text.matchAll(/\b(GET|POST|PUT|PATCH|DELETE)\b/g)].map((x) => x[1]) : [m[1]]
      for (const base of bases) {
        for (const one of paths.length > 0 ? paths : ['']) {
          const full = canonicalPath(context, base, one).toLowerCase()
          found.add(`any ${full}`)
          for (const verb of verbs.length > 0 ? verbs : ['get', 'post', 'put', 'patch', 'delete']) found.add(`${verb.toLowerCase()} ${full}`)
        }
      }
    }
  }
  return found
}

const escape = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const parts = (template) => template.split('{}')
const fragment = (template) => parts(template).map((p) => p.trim()).sort((a, b) => b.length - a.length)[0]

function evidence(slice, stage) {
  const at = LEDGER_STAGES.indexOf(stage)
  const context = { at, mode: slice.mode }
  if (at >= 1) {
    context.recorded = recordings(slice.dir)
    context.covered = new Set()
    const endpoints = slice.ledger.items.filter((i) => i.type === 'endpoint').map((i) => {
      const [method, route] = i.name.split(' ')
      return { id: i.id, method, holes: parts(route).length, pattern: new RegExp(`^${parts(route).map(escape).join('[^/]+')}/?$`, 'i') }
    })
    for (const request of context.recorded.requests) {
      const [method, url] = request.split(' ')
      const route = url.split('?')[0]
      const best = endpoints.filter((e) => (e.method === 'ANY' || e.method === method.toUpperCase()) && e.pattern.test(route)).sort((a, b) => a.holes - b.holes)[0]
      if (best) context.covered.add(best.id)
    }
  }
  if (at >= 2) {
    const file = path.join(slice.dir, 'plan.json')
    context.units = fs.existsSync(file) ? (readJson(file).units ?? []).filter((u) => !u.skip) : []
  }
  if (at >= 3) {
    context.main = readAll(slice.target && path.join(slice.target, 'src/main'), /./)
    context.mainText = context.main.map((f) => f.text.replace(/"\s*\+\s*"/g, '').replaceAll('\\"', '"')).join('\n')
    context.mappings = javaMappings(context.main)
  }
  if (at >= 4) context.tests = ['src/test', 'src/integrationTest'].flatMap((d) => readAll(slice.target && path.join(slice.target, d), /\.(?:java|kt)$/))
  return context
}

/** `path/File.java#member`: the path may be shortened from the left. */
function refersTo(files, reference) {
  const [file, member] = reference.split('#')
  if (!member) return false
  const found = files.find((f) => f.file === file || f.file.endsWith(`/${file}`) || `src/main/${f.file}` === file || file.endsWith(`/src/main/${f.file}`))
  return found !== undefined && new RegExp(`(?<![\\w-])${escape(member)}(?![\\w-])`).test(found.text)
}

function unitsOf(item, context) {
  if (item.unit) return context.units.filter((u) => u.id === item.unit)
  return context.units.filter((u) => (u.source_files ?? []).some((f) => f === item.file || f.endsWith(`/${item.file}`) || f === item.name))
}

function itemProblems(item, context) {
  const problems = []
  const add = (message) => problems.push(`${item.id}: ${message}`)
  const { at, mode } = context
  if (item.excluded) {
    if (at < 2) return problems
    const allowed = mode === 'part' ? [...EXCLUSIONS, 'out-of-scope'] : EXCLUSIONS
    if (!allowed.includes(item.excluded.as)) add(`excluded.as must be one of ${allowed.join(', ')}`)
    if (!(typeof item.excluded.reason === 'string' && item.excluded.reason.trim())) add('excluded.reason is missing')
    if (mode !== 'part' && NEVER_EXCLUDED.has(item.type)) add(`a whole-app conversion cannot leave out ${item.type === 'endpoint' ? 'an' : 'a'} ${item.type}`)
    return problems
  }
  const targets = item.target ?? []
  const proof = item.proof ?? []
  if (at >= 1 && !item.not_recorded) {
    if (item.type === 'endpoint' && !context.covered.has(item.id)) add('no recorded request: add a scenario, or say why in not_recorded')
    if (item.type === 'message' && !new RegExp(parts(item.name).map(escape).join('[\\s\\S]*?')).test(context.recorded.answers)) {
      add('not seen in any recorded answer: add a scenario, or say why in not_recorded')
    }
  }
  if (at >= 2 && unitsOf(item, context).length === 0) add(item.unit ? `unit ${item.unit} is not in plan.json` : 'no unit converts it: add its file to a unit, or exclude it with a reason')
  if (at >= 3) {
    for (const target of targets) if (!refersTo(context.main, target)) add(`target ${target} does not exist (use File.java#member)`)
    if (targets.length === 0) {
      const [method, route] = item.name.split(' ')
      if (item.type === 'endpoint' && !context.mappings.has(`${method} ${route}`.toLowerCase())) add('no controller method maps it')
      if (item.type === 'message' && !context.mainText.includes(fragment(item.name))) add('not in the Java code')
      if (item.type === 'table' && !new RegExp(`\\b${escape(item.name)}\\b`, 'i').test(context.mainText)) add('not in the Java code')
      if (NEEDS_TARGET.has(item.type)) add('no target: name the Java member that holds this logic')
    }
  }
  if (at >= 4 && NEEDS_PROOF.has(item.type)) {
    if (proof.length === 0) add('no proof: name the scenario or test (TestClass#method) that exercises it')
    for (const one of proof) {
      const [file, method] = one.split('#')
      const isTest = method && context.tests.some((t) => new RegExp(`(?:^|/)${escape(file)}\\.(?:java|kt)$`).test(t.file) && new RegExp(`\\b${escape(method)}\\s*\\(`).test(t.text))
      if (!isTest && !context.recorded.names.has(one)) add(`proof ${one} does not exist`)
    }
  }
  return problems
}

function load(dir) {
  const slice = open(dir)
  if (!fs.existsSync(ledgerFile(dir))) return null
  slice.ledger = readJson(ledgerFile(dir))
  return slice
}

/** Problems of the ledger at the end of a stage. A stage also needs everything the earlier stages need. */
export function checkLedger(dir, stage) {
  if (!LEDGER_STAGES.includes(stage)) throw new Error(`--stage must be one of ${LEDGER_STAGES.join(', ')}`)
  const slice = load(dir)
  if (!slice) return ['ledger.json is missing: run logic-ledger.mjs refresh']
  const { ledger } = slice
  const fresh = extractSlice(slice)
  const known = new Set(ledger.items.map((i) => i.id))
  const problems = fresh.items.filter((i) => !known.has(i.id)).map((i) => `${i.id} is in the source but not in ledger.json: run logic-ledger.mjs refresh`)
  if (fresh.items.length === 0) problems.push('nothing was found in the source: check source.path and source.scope in run.json')
  const reviewed = (file) => typeof ledger.reviewed?.[file] === 'string' && ledger.reviewed[file].trim() !== ''
  const toRead = new Set(ledger.items.filter((i) => ['function', 'endpoint', 'step'].includes(i.type)).map((i) => i.file))
  for (const file of toRead) if (!reviewed(file)) problems.push(`${file} has not been read for business rules: add it to reviewed`)
  for (const u of fresh.unclear) if (!toRead.has(u.file) && !reviewed(u.file)) problems.push(`${u.file}:${u.line} ${u.why}: read it by hand and add it to reviewed`)
  const context = evidence(slice, stage)
  return [...problems, ...ledger.items.flatMap((item) => itemProblems(item, context))]
}

export function summary(dir) {
  const slice = load(dir)
  if (!slice) throw new Error('ledger.json is missing')
  const context = evidence(slice, 'final-verify')
  const result = {}
  for (const item of slice.ledger.items) {
    const row = (result[item.type] ??= { total: 0, converted: 0, excluded: 0, open: 0 })
    row.total += 1
    if (itemProblems(item, context).length > 0) row.open += 1
    else if (item.excluded) row.excluded += 1
    else row.converted += 1
  }
  const listed = (test, value) => slice.ledger.items.filter(test).map((i) => ({ id: i.id, ...value(i) }))
  return {
    mode: slice.mode,
    ...result,
    exclusions: listed((i) => i.excluded, (i) => i.excluded),
    not_recorded: listed((i) => i.not_recorded, (i) => ({ reason: i.not_recorded })),
    read_by_hand: slice.ledger.unclear,
  }
}

/** Size of an application, to choose between one run and a queue of slices. */
export function measure(root, { kind, profile } = {}) {
  const text = profile && fs.existsSync(profile) ? fs.readFileSync(profile, 'utf8') : ''
  const limit = (name, fallback) => Number(new RegExp(`^\\s*${name}:\\s*(\\d+)`, 'm').exec(text)?.[1] ?? fallback)
  const limits = { endpoints: limit('whole_app_max_endpoints', DEFAULT_LIMITS.endpoints), source_lines: limit('whole_app_max_source_lines', DEFAULT_LIMITS.source_lines) }
  const found = extract(root, { kind })
  const endpoints = found.items.filter((i) => i.type === 'endpoint').length
  const fits = endpoints <= limits.endpoints && found.source_lines <= limits.source_lines
  return { mode: fits ? 'app' : 'queue', endpoints, source_lines: found.source_lines, files: found.files, limits, unclear: found.unclear }
}

function option(args, name) {
  const index = args.indexOf(name)
  return index === -1 ? undefined : args[index + 1]
}

export function main(argv) {
  const [command, dir, ...rest] = argv
  try {
    if (command === 'measure' && dir && option(rest, '--kind')) {
      console.log(JSON.stringify(measure(path.resolve(dir), { kind: option(rest, '--kind'), profile: option(rest, '--profile') ?? 'conversion.profile.yaml' }), null, 2))
      return 0
    }
    if (command === 'refresh' && dir) {
      const { ledger, dropped } = refresh(dir)
      const counts = {}
      for (const item of ledger.items) counts[item.type] = (counts[item.type] ?? 0) + 1
      console.log(JSON.stringify({ mode: ledger.mode, counts, unclear: ledger.unclear, dropped }, null, 2))
      return 0
    }
    if (command === 'update' && dir && rest[0]) {
      update(dir, readJson(rest[0]))
      console.log('ledger updated')
      return 0
    }
    if (command === 'check' && dir && option(rest, '--stage')) {
      const problems = checkLedger(dir, option(rest, '--stage'))
      for (const problem of problems) console.error(problem)
      console.log(problems.length === 0 ? 'ledger ok' : `${problems.length} problem(s)`)
      return problems.length === 0 ? 0 : 3
    }
    if (command === 'summary' && dir) {
      console.log(JSON.stringify(summary(dir), null, 2))
      return 0
    }
  } catch (error) {
    console.error(String(error.message ?? error))
    return 1
  }
  console.error('usage: logic-ledger.mjs measure <source dir> --kind <kind> | refresh <slice dir> | update <slice dir> <patch.json> | check <slice dir> --stage <stage> | summary <slice dir>')
  return 1
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
