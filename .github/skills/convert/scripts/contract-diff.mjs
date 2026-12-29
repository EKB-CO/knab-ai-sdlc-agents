#!/usr/bin/env node
// Compare recorded and replayed HTTP exchanges. No dependencies.
//
//   node contract-diff.mjs compare <recorded.json> <replayed.json> [--volatile <file>] [--out <file>]
//   node contract-diff.mjs volatile <recording-1.json> <recording-2.json> [--out <file>]
//   node contract-diff.mjs openapi-subset <openapi.json> <call log file or folder>...
//
// Files hold { exchanges: [{ id, request: {...}, response: { status, content_type, headers?, body } }],
// volatile: [{ id?, paths: ["$.createdAt", "$.items[*].id"], headers?: ["x-request-id"] }] }.
// Response headers are compared when the recording has them: missing or changed ones fail, extra ones are noted. Exit codes: 0 equal, 1 differences or bad input.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})$/

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'))
}

function typeOf(value) {
  if (value === null) return 'null'
  if (Array.isArray(value)) return 'array'
  return typeof value
}

function mediaType(value) {
  return typeof value === 'string' ? value.split(';')[0].trim().toLowerCase() : null
}

/** A JSON body: a parsed value as it is, or a string that parses when the content type says JSON. */
function bodyValue(response) {
  const body = response?.body
  if (typeof body === 'string' && (mediaType(response.content_type) ?? '').includes('json')) {
    try {
      return { json: true, value: JSON.parse(body) }
    } catch {
      return { json: false, value: body }
    }
  }
  if (typeof body === 'string') return { json: false, value: body }
  return { json: true, value: body ?? null }
}

// Set by the server or the connection, not by the application.
const TRANSPORT_HEADERS = new Set([
  'connection', 'content-encoding', 'content-length', 'content-type', 'date', 'etag', 'keep-alive', 'server',
  'transfer-encoding', 'vary', 'via', 'x-powered-by',
])

function contractHeaders(response) {
  const result = new Map()
  for (const [name, value] of Object.entries(response?.headers ?? {})) {
    const key = name.toLowerCase()
    if (!TRANSPORT_HEADERS.has(key)) result.set(key, String(value))
  }
  return result
}

/** Cookie values are credentials: compare names and attributes only. */
function headerValue(name, value) {
  if (name !== 'set-cookie') return value
  return value.replace(/(^|, )([^=;,\s]+)=[^;]*/g, '$1$2=*').replace(/expires=[^;]+/gi, 'expires=*')
}

function diffHeaders(recorded, replayed, volatileEntries, id, out) {
  if (!recorded.headers) return
  const any = new Set(
    volatileEntries.filter((e) => e.id === undefined || e.id === id).flatMap((e) => e.headers ?? []).map((h) => h.toLowerCase()),
  )
  const before = contractHeaders(recorded)
  const after = contractHeaders(replayed)
  for (const [name, value] of before) {
    if (!after.has(name)) out.differences.push({ kind: 'missing-header', path: name, detail: 'header is missing' })
    else if (any.has(name) || value.includes('${REDACTED}') && name !== 'set-cookie') continue
    else if (headerValue(name, value) !== headerValue(name, after.get(name))) {
      out.differences.push({ kind: 'header', path: name, detail: `${JSON.stringify(headerValue(name, value))} became ${JSON.stringify(headerValue(name, after.get(name)))}` })
    }
  }
  for (const name of after.keys()) {
    if (!before.has(name)) out.notes.push({ path: name, detail: 'header is not in the recording' })
  }
}

function patternToRegex(pattern) {
  const escaped = pattern.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return new RegExp('^' + escaped.replace(/\\\[\\\*\\\]/g, '\\[\\d+\\]') + '$')
}

function volatileMatcher(entries, id) {
  const patterns = []
  for (const entry of entries ?? []) {
    if (entry.id !== undefined && entry.id !== id) continue
    for (const p of entry.paths ?? []) patterns.push(patternToRegex(p))
  }
  return (p) => patterns.some((re) => re.test(p))
}

function diffValues(expected, actual, at, isVolatile, out) {
  if (isVolatile(at)) {
    if (typeOf(expected) !== typeOf(actual)) {
      out.differences.push({ kind: 'volatile-type', path: at, detail: `${typeOf(expected)} became ${typeOf(actual)}` })
    }
    return
  }
  if (typeOf(expected) !== typeOf(actual)) {
    out.differences.push({ kind: 'type', path: at, detail: `${typeOf(expected)} became ${typeOf(actual)}` })
    return
  }
  if (Array.isArray(expected)) {
    if (expected.length !== actual.length) {
      out.differences.push({ kind: 'array-length', path: at, detail: `${expected.length} items became ${actual.length}` })
    }
    const common = Math.min(expected.length, actual.length)
    for (let i = 0; i < common; i += 1) diffValues(expected[i], actual[i], `${at}[${i}]`, isVolatile, out)
    return
  }
  if (expected !== null && typeof expected === 'object') {
    for (const key of Object.keys(expected)) {
      if (!(key in actual)) out.differences.push({ kind: 'missing-field', path: `${at}.${key}`, detail: 'field is missing' })
      else diffValues(expected[key], actual[key], `${at}.${key}`, isVolatile, out)
    }
    for (const key of Object.keys(actual)) {
      if (!(key in expected)) out.differences.push({ kind: 'extra-field', path: `${at}.${key}`, detail: 'field is not in the recording' })
    }
    return
  }
  if (expected === actual) return
  if (typeof expected === 'string' && typeof actual === 'string' && ISO.test(expected) && ISO.test(actual)) {
    if (Date.parse(expected) === Date.parse(actual)) {
      out.notes.push({ path: at, detail: `same instant in another notation: ${expected} and ${actual}` })
      return
    }
  }
  out.differences.push({ kind: 'value', path: at, detail: `${JSON.stringify(expected)} became ${JSON.stringify(actual)}` })
}

export function compareExchange(recorded, replayed, volatileEntries) {
  const out = { differences: [], notes: [] }
  const rr = recorded.response ?? {}
  const pr = replayed.response ?? {}
  if (rr.status !== pr.status) {
    out.differences.push({ kind: 'status', path: '', detail: `${rr.status} became ${pr.status}` })
  }
  if (mediaType(rr.content_type) !== mediaType(pr.content_type)) {
    out.differences.push({
      kind: 'content-type',
      path: '',
      detail: `${mediaType(rr.content_type)} became ${mediaType(pr.content_type)}`,
    })
  }
  diffHeaders(rr, pr, volatileEntries ?? [], recorded.id, out)
  const a = bodyValue(rr)
  const b = bodyValue(pr)
  if (a.json && b.json) {
    diffValues(a.value, b.value, '$', volatileMatcher(volatileEntries, recorded.id), out)
  } else if (a.value !== b.value) {
    out.differences.push({ kind: 'text', path: '', detail: 'body text differs' })
  }
  return out
}

export function compareContracts(recorded, replayed, extraVolatile = []) {
  const volatileEntries = [...(recorded.volatile ?? []), ...extraVolatile]
  const replays = new Map((replayed.exchanges ?? []).map((e) => [e.id, e]))
  const result = { summary: { total: 0, passed: 0, failed: 0, noted: 0 }, differences: [], notes: [] }
  // Lets conv-state.mjs tell which code was tested.
  if (replayed.target_digest) result.target_digest = replayed.target_digest
  const seen = new Set()
  for (const exchange of recorded.exchanges ?? []) {
    result.summary.total += 1
    seen.add(exchange.id)
    const other = replays.get(exchange.id)
    if (!other) {
      result.summary.failed += 1
      result.differences.push({ id: exchange.id, kind: 'missing-exchange', path: '', detail: 'not replayed' })
      continue
    }
    const one = compareExchange(exchange, other, volatileEntries)
    if (one.differences.length > 0) result.summary.failed += 1
    else result.summary.passed += 1
    if (one.notes.length > 0) result.summary.noted += 1
    for (const d of one.differences) result.differences.push({ id: exchange.id, ...d })
    for (const n of one.notes) result.notes.push({ id: exchange.id, ...n })
  }
  for (const id of replays.keys()) {
    if (!seen.has(id)) {
      result.summary.failed += 1
      result.differences.push({ id, kind: 'extra-exchange', path: '', detail: 'replayed but not recorded' })
    }
  }
  return result
}

function collectChangedPaths(a, b, at, paths) {
  if (typeOf(a) !== typeOf(b)) {
    paths.add(at)
    return
  }
  if (Array.isArray(a)) {
    if (a.length !== b.length) paths.add(at)
    for (let i = 0; i < Math.min(a.length, b.length); i += 1) collectChangedPaths(a[i], b[i], `${at}[${i}]`, paths)
    return
  }
  if (a !== null && typeof a === 'object') {
    for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {
      if (key in a && key in b) collectChangedPaths(a[key], b[key], `${at}.${key}`, paths)
      else paths.add(`!${at}.${key}`)
    }
    return
  }
  if (a !== b) paths.add(at)
}

/**
 * Body paths whose values differ between two recordings of the same probes. A field that is present in only one
 * recording is not volatile (presence is part of the contract): the probe is listed under `unstable` instead.
 */
export function findVolatile(first, second) {
  const byId = new Map((second.exchanges ?? []).map((e) => [e.id, e]))
  const volatile = []
  const unstable = []
  for (const one of first.exchanges ?? []) {
    const two = byId.get(one.id)
    if (!two) {
      unstable.push(one.id)
      continue
    }
    if (one.response?.status !== two.response?.status || mediaType(one.response?.content_type) !== mediaType(two.response?.content_type)) {
      unstable.push(one.id)
      continue
    }
    const changedHeaders = []
    const h1 = contractHeaders(one.response)
    const h2 = contractHeaders(two.response)
    for (const name of new Set([...h1.keys(), ...h2.keys()])) {
      if (!h1.has(name) || !h2.has(name)) unstable.push(one.id)
      else if (headerValue(name, h1.get(name)) !== headerValue(name, h2.get(name))) changedHeaders.push(name)
    }
    if (changedHeaders.length > 0) volatile.push({ id: one.id, paths: [], headers: changedHeaders.sort() })
    const a = bodyValue(one.response)
    const b = bodyValue(two.response)
    if (!a.json || !b.json) {
      if (a.value !== b.value) unstable.push(one.id)
      continue
    }
    const paths = new Set()
    collectChangedPaths(a.value, b.value, '$', paths)
    const shape = [...paths].some((p) => p.startsWith('!'))
    if (shape) unstable.push(one.id)
    const changed = [...paths].filter((p) => !p.startsWith('!'))
    if (changed.length > 0) {
      volatile.push({ id: one.id, paths: [...new Set(changed.map((p) => p.replace(/\[\d+\]/g, '[*]')))].sort() })
    }
  }
  return { volatile, unstable: [...new Set(unstable)] }
}

function templateToRegex(template) {
  const parts = template.replace(/\/+$/, '').split('/').map((segment) => (/^\{[^}]+\}$/.test(segment) ? '[^/]+' : segment.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')))
  return new RegExp('^' + (parts.join('/') || '') + '/?$')
}

function logFiles(target) {
  const stat = fs.statSync(target)
  if (stat.isFile()) return [target]
  return fs
    .readdirSync(target)
    .filter((name) => name.endsWith('.json'))
    .sort()
    .map((name) => path.join(target, name))
}

function callsOf(document) {
  if (Array.isArray(document)) return document
  return Array.isArray(document?.calls) ? document.calls : []
}

/** Calls (method and path) that are not in the OpenAPI document. */
export function openapiSubset(openapi, logs) {
  const bases = ['']
  for (const server of openapi.servers ?? []) {
    try {
      const base = new URL(server.url, 'http://localhost').pathname.replace(/\/+$/, '')
      if (base && !bases.includes(base)) bases.push(base)
    } catch {
      // a server url that is not a URL: ignore it
    }
  }
  const operations = []
  for (const [template, item] of Object.entries(openapi.paths ?? {})) {
    for (const method of Object.keys(item)) {
      if (['get', 'put', 'post', 'delete', 'options', 'head', 'patch', 'trace'].includes(method)) {
        for (const base of bases) operations.push({ method: method.toUpperCase(), regex: templateToRegex(base + template) })
      }
    }
  }
  const seen = new Map()
  let checked = 0
  for (const { name, document } of logs) {
    for (const call of callsOf(document)) {
      const pathname = String(call.path ?? '').split('?')[0]
      const method = String(call.method ?? '').toUpperCase()
      checked += 1
      const allowed = operations.some((op) => op.method === method && op.regex.test(pathname))
      if (!allowed) {
        const key = `${method} ${pathname}`
        const entry = seen.get(key) ?? { method, path: pathname, logs: new Set() }
        entry.logs.add(name)
        seen.set(key, entry)
      }
    }
  }
  const violations = [...seen.values()].map((v) => ({ method: v.method, path: v.path, logs: [...v.logs].sort() }))
  return { checked, violations }
}

function option(args, name) {
  const index = args.indexOf(name)
  return index === -1 ? undefined : args[index + 1]
}

/** Arguments that are not an option or the value of one. */
function positionals(args) {
  const result = []
  for (let i = 0; i < args.length; i += 1) {
    if (args[i] === '--volatile' || args[i] === '--out') i += 1
    else result.push(args[i])
  }
  return result
}

function usage() {
  console.error(
    'usage: contract-diff.mjs compare <recorded> <replayed> [--volatile f] [--out f] | volatile <rec1> <rec2> [--out f] | openapi-subset <openapi> <logs>...',
  )
  return 1
}

function emit(result, args) {
  const out = option(args, '--out')
  const text = JSON.stringify(result, null, 2) + '\n'
  if (out) fs.writeFileSync(out, text)
  console.log(text)
}

export function main(argv) {
  const [command, ...rest] = argv
  const files = positionals(rest)
  try {
    if (command === 'compare' && files.length >= 2) {
      const extra = option(rest, '--volatile')
      const result = compareContracts(readJson(files[0]), readJson(files[1]), extra ? (readJson(extra).volatile ?? []) : [])
      emit(result, rest)
      return result.summary.failed > 0 ? 1 : 0
    }
    if (command === 'volatile' && files.length >= 2) {
      emit(findVolatile(readJson(files[0]), readJson(files[1])), rest)
      return 0
    }
    if (command === 'openapi-subset' && files.length >= 2) {
      const logs = files
        .slice(1)
        .flatMap((target) => logFiles(target))
        .map((file) => ({ name: path.basename(file), document: readJson(file) }))
      const result = openapiSubset(readJson(files[0]), logs)
      emit(result, rest)
      return result.violations.length > 0 ? 1 : 0
    }
  } catch (error) {
    console.error(String(error.message ?? error))
    return 1
  }
  return usage()
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
