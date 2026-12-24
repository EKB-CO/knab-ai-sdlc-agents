#!/usr/bin/env node
// Queue of slices for an application that is too big for one run. No dependencies.
//
//   node app-backlog.mjs init  <app dir> --kind <kind> --source <path> --target <path>
//   node app-backlog.mjs check <app dir>             is every source file in a slice, are the dependencies sound
//   node app-backlog.mjs start <app dir> <slice id>  create the slice's run.json from the backlog
//   node app-backlog.mjs next  <app dir>             same answers as conv-state.mjs next, plus the slice
//
// <app dir> is .conversion/<app>/ and holds app.json; each slice has its own folder .conversion/<slice id>/ next to it.
// See references/app-backlog.md. Exit codes: 0 ok, run or done; 1 bad usage or problems; 2 blocked.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { init, loadContract, next, readRun } from './conv-state.mjs'
import { extract } from './logic-ledger.mjs'

const NEVER_LEFT_OUT = new Set(['endpoint', 'job', 'rule'])
const readJson = (file) => JSON.parse(fs.readFileSync(file, 'utf8'))
const rootOf = (dir) => path.resolve(dir, '..', '..')
const sliceDir = (dir, id) => path.join(path.resolve(dir, '..'), id)
const exists = (dir, id) => fs.existsSync(path.join(sliceDir(dir, id), 'run.json'))

export const isApp = (dir) => fs.existsSync(path.join(dir, 'app.json'))

function readApp(dir) {
  if (!isApp(dir)) throw new Error(`app.json not found in ${dir}`)
  return readJson(path.join(dir, 'app.json'))
}

export function initApp(dir, { kind, source, target }) {
  if (isApp(dir) || fs.existsSync(path.join(dir, 'run.json'))) throw new Error(`${dir} already holds a run`)
  if (!/-spring$/.test(kind ?? '')) throw new Error('--kind must be a backend kind (node-spring, dotnet-spring, appian-spring)')
  if (!source || !target) throw new Error('--source and --target are required')
  const app = { schema: 1, app: path.basename(path.resolve(dir)), kind, source: { repo_root: '.', path: source }, target: { path: target }, slices: [], left_out: [] }
  fs.mkdirSync(dir, { recursive: true })
  fs.writeFileSync(path.join(dir, 'app.json'), JSON.stringify(app, null, 2) + '\n')
  return app
}

function sourceItems(dir, app) {
  const source = path.resolve(rootOf(dir), app.source.repo_root ?? '.', app.source.path ?? '')
  const inside = path.relative(source, path.resolve(rootOf(dir), app.target.path)).split(path.sep).join('/')
  return extract(source, { kind: app.kind, ignore: inside.startsWith('..') ? [] : [inside] })
}

const covers = (scope, file) => scope.some((entry) => file === entry || file.startsWith(`${entry.replace(/\/$/, '')}/`))

/** Slice ids, dependencies first; what is left in a cycle is returned as `cycle`. */
function order(slices) {
  const done = new Set()
  const sorted = []
  let rest = slices
  while (rest.length > 0) {
    const ready = rest.filter((s) => (s.depends_on ?? []).every((d) => done.has(d) || !slices.some((x) => x.id === d)))
    if (ready.length === 0) break
    for (const slice of ready) {
      done.add(slice.id)
      sorted.push(slice)
    }
    rest = rest.filter((s) => !done.has(s.id))
  }
  return { sorted, cycle: rest.map((s) => s.id) }
}

export function backlogProblems(dir) {
  const app = readApp(dir)
  const { items, unclear } = sourceItems(dir, app)
  const files = [...new Set([...items, ...unclear].map((i) => i.file))]
  const slices = app.slices ?? []
  const leftOut = app.left_out ?? []
  const problems = []
  const ids = slices.map((s) => s.id)
  if (files.length === 0) problems.push('nothing was found in the source: check source.path in app.json')
  if (slices.length === 0) problems.push('app.json has no slices yet')
  for (const [index, slice] of slices.entries()) {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(slice.id ?? '') || slice.id === app.app || ids.indexOf(slice.id) !== index) problems.push(`${slice.id}: a slice needs its own id in lowercase kebab case`)
    if (!(slice.scope?.length > 0)) problems.push(`${slice.id}: scope is empty`)
    for (const entry of slice.scope ?? []) if (!files.some((file) => covers([entry], file))) problems.push(`${slice.id}: scope ${entry} matches no source file with logic`)
    for (const other of slice.depends_on ?? []) if (!ids.includes(other)) problems.push(`${slice.id}: depends on ${other}, which is not a slice`)
  }
  const { cycle } = order(slices)
  if (cycle.length > 0) problems.push(`${cycle.join(', ')} depend on each other`)
  for (const { file, reason } of leftOut) {
    const lost = items.find((i) => i.file === file && NEVER_LEFT_OUT.has(i.type))
    if (lost) problems.push(`${file} ${lost.type === 'endpoint' ? 'answers requests' : 'runs a job'}, so it cannot be left out`)
    if (!(typeof reason === 'string' && reason.trim())) problems.push(`${file}: left out without a reason`)
  }
  for (const file of files) {
    if (!slices.some((s) => covers(s.scope ?? [], file)) && !leftOut.some((l) => l.file === file)) problems.push(`${file} is in no slice`)
  }
  return problems
}

/** Every stage has a finished status; whether the evidence still holds is checked at the end. */
function finished(dir, id) {
  if (!exists(dir, id)) return false
  const contract = loadContract()
  const run = readRun(sliceDir(dir, id))
  return contract.stages.every((s) => contract.done_statuses.includes(run.stages?.[s.id]?.status))
}

/** Logic of the application that no slice's ledger has as converted. */
function uncovered(dir, app) {
  const converted = new Set()
  for (const { id } of app.slices) {
    const file = path.join(sliceDir(dir, id), 'ledger.json')
    if (!fs.existsSync(file)) continue
    for (const item of readJson(file).items) if (!item.excluded || (item.excluded.as !== 'out-of-scope' && !NEVER_LEFT_OUT.has(item.type))) converted.add(item.id)
  }
  const leftOut = new Set((app.left_out ?? []).map((l) => l.file))
  return sourceItems(dir, app).items.filter((i) => !converted.has(i.id) && !leftOut.has(i.file)).map((i) => `${i.id} is converted by no slice`)
}

const listed = (problems) => problems.slice(0, 10).join('; ') + (problems.length > 10 ? `; and ${problems.length - 10} more` : '')

export function nextInApp(dir) {
  const app = readApp(dir)
  const problems = backlogProblems(dir)
  if (problems.length > 0) return { state: 'run', stage: 'backlog', note: `complete app.json: ${listed(problems)}` }

  const blocked = []
  for (const slice of order(app.slices).sorted) {
    if (finished(dir, slice.id)) continue
    const waiting = (slice.depends_on ?? []).filter((d) => !finished(dir, d))
    if (waiting.length > 0) {
      blocked.push(`${slice.id}: waits for ${waiting.join(', ')}`)
      continue
    }
    if (!exists(dir, slice.id)) return { state: 'run', slice: slice.id, stage: 'intake', note: 'create it with app-backlog.mjs start' }
    const result = next(sliceDir(dir, slice.id))
    if (result.state !== 'blocked') return { state: result.state, slice: slice.id, ...result }
    blocked.push(`${slice.id}: ${result.reason}`)
  }
  if (blocked.length > 0) return { state: 'blocked', reason: blocked.join('; ') }

  // Every slice shares one target, so each must be proven on the code as it is after the last one.
  const open = app.slices.map(({ id }) => ({ id, ...next(sliceDir(dir, id)) })).filter((r) => r.state !== 'done').map((r) => `${r.id}: ${r.reason ?? r.note ?? r.state}`)
  const missing = [...open, ...uncovered(dir, app)]
  if (missing.length > 0) return { state: 'run', stage: 'app-verify', note: listed(missing) }
  const report = path.join(dir, 'report.md')
  if (!fs.existsSync(report) || fs.statSync(report).size === 0) return { state: 'run', stage: 'app-report', note: 'write report.md for the whole application' }
  return { state: 'done' }
}

export function startSlice(dir, id) {
  const app = readApp(dir)
  const slice = app.slices.find((s) => s.id === id)
  if (!slice) throw new Error(`${id} is not in app.json`)
  for (const other of slice.depends_on ?? []) if (!finished(dir, other)) throw new Error(`${other} is not finished, and ${id} depends on it`)
  const target = sliceDir(dir, id)
  const run = init(target, { kind: app.kind, slice: id })
  run.app = app.app
  run.source = { ...app.source, mode: 'part', scope: slice.scope, scope_note: slice.why ?? `slice of ${app.app}` }
  run.target = { path: app.target.path, branch: `conv/${app.app}` }
  fs.writeFileSync(path.join(target, 'run.json'), JSON.stringify(run, null, 2) + '\n')
  return run
}

function option(args, name) {
  const index = args.indexOf(name)
  return index === -1 ? undefined : args[index + 1]
}

export function main(argv) {
  const [command, dir, ...rest] = argv
  try {
    if (command === 'init' && dir) {
      initApp(dir, { kind: option(rest, '--kind'), source: option(rest, '--source'), target: option(rest, '--target') })
      console.log(`created ${path.join(dir, 'app.json')}`)
      return 0
    }
    if (command === 'check' && dir) {
      const problems = backlogProblems(dir)
      for (const problem of problems) console.error(problem)
      console.log(problems.length === 0 ? 'backlog ok' : `${problems.length} problem(s)`)
      return problems.length === 0 ? 0 : 1
    }
    if (command === 'start' && dir && rest[0]) {
      startSlice(dir, rest[0])
      console.log(`created ${path.join(sliceDir(dir, rest[0]), 'run.json')}`)
      return 0
    }
    if (command === 'next' && dir) {
      const result = nextInApp(dir)
      console.log(JSON.stringify(result, null, 2))
      return result.state === 'blocked' ? 2 : 0
    }
  } catch (error) {
    console.error(String(error.message ?? error))
    return 1
  }
  console.error('usage: app-backlog.mjs init <app dir> --kind <kind> --source <path> --target <path> | check <app dir> | start <app dir> <slice id> | next <app dir>')
  return 1
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
