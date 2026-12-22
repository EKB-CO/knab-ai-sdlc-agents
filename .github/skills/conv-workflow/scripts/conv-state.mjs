#!/usr/bin/env node
// State helper for a conversion slice (.conversion/<slice>/run.json). No dependencies.
//
//   node conv-state.mjs init <slice dir> --kind <kind> --slice <id>
//   node conv-state.mjs validate <slice dir>
//   node conv-state.mjs next <slice dir>
//   node conv-state.mjs sequence <slice dir>
//   node conv-state.mjs reset <slice dir> --to <stage>
//
// Exit codes: 0 ok (validate), run, rework, done (next); 1 problems or bad usage; 2 blocked (next).
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const skillRoot = path.resolve(here, '..')
const REASON_REQUIRED = new Set(['warned', 'failed', 'skipped', 'blocked'])
const SOURCE_INTEGRITY_STATUSES = new Set(['unknown', 'clean', 'drift', 'missing', 'skipped'])

export function loadContract() {
  return JSON.parse(fs.readFileSync(path.join(skillRoot, 'references', 'stages.json'), 'utf8'))
}

/** Parses a leading `---` block of `key: value` lines. Returns {} when there is none. */
export function parseFrontmatter(text) {
  const normalized = text.replace(/\r\n/g, '\n')
  if (!normalized.startsWith('---\n')) return {}
  const end = normalized.indexOf('\n---', 4)
  if (end === -1) return {}
  const result = {}
  for (const line of normalized.slice(4, end).split('\n')) {
    const match = /^([A-Za-z_][\w-]*):\s*(.*)$/.exec(line)
    if (!match) continue
    result[match[1]] = match[2].replace(/\s+#.*$/, '').trim()
  }
  return result
}

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'))
}

export function readRun(dir) {
  const file = path.join(dir, 'run.json')
  if (!fs.existsSync(file)) throw new Error(`run.json not found in ${dir}`)
  return readJson(file)
}

/** Status of a gate file, or 'missing' when it does not exist, or 'invalid' when it has no usable status. */
export function gateStatus(dir, run, name) {
  const gate = run.gates?.[name]
  const rel = typeof gate?.file === 'string' ? gate.file : `gates/${name}.md`
  const file = path.join(dir, rel)
  if (!fs.existsSync(file)) return 'missing'
  const status = parseFrontmatter(fs.readFileSync(file, 'utf8')).status
  return status ? status : 'invalid'
}

export function validate(dir) {
  const contract = loadContract()
  const errors = []
  const warnings = []
  let run
  try {
    run = readRun(dir)
  } catch (error) {
    return { ok: false, errors: [String(error.message ?? error)], warnings }
  }
  if (run.schema !== 1) errors.push('schema must be 1')
  if (typeof run.slice !== 'string' || run.slice === '') errors.push('slice must be a non-empty string')
  if (!contract.kinds.includes(run.kind)) errors.push(`kind must be one of ${contract.kinds.join(', ')}`)
  if (typeof run.stages !== 'object' || run.stages === null) {
    errors.push('stages is missing')
    return { ok: false, errors, warnings }
  }
  const sourceIntegrity = run.source_integrity
  if (sourceIntegrity !== undefined) {
    if (typeof sourceIntegrity !== 'object' || sourceIntegrity === null) {
      errors.push('source_integrity must be an object')
    } else {
      if (typeof sourceIntegrity.file !== 'string' || sourceIntegrity.file === '') {
        errors.push('source_integrity.file must be a path')
      }
      if (!SOURCE_INTEGRITY_STATUSES.has(sourceIntegrity.status)) {
        errors.push(`source_integrity.status must be one of ${Array.from(SOURCE_INTEGRITY_STATUSES).join(', ')}`)
      }
      if (sourceIntegrity.last_checked !== null && sourceIntegrity.last_checked !== undefined && typeof sourceIntegrity.last_checked !== 'string') {
        errors.push('source_integrity.last_checked must be a string or null')
      }
      if (sourceIntegrity.reason !== null && sourceIntegrity.reason !== undefined && typeof sourceIntegrity.reason !== 'string') {
        errors.push('source_integrity.reason must be a string or null')
      }
    }
  }

  const ids = contract.stages.map((s) => s.id)
  for (const id of Object.keys(run.stages)) {
    if (!ids.includes(id)) errors.push(`unknown stage ${id}`)
  }
  let inProgress = 0
  for (const stage of contract.stages) {
    const entry = run.stages[stage.id]
    if (!entry) {
      errors.push(`stage ${stage.id} is missing`)
      continue
    }
    if (!contract.statuses.includes(entry.status)) {
      errors.push(`stage ${stage.id}: invalid status ${JSON.stringify(entry.status)}`)
      continue
    }
    if (entry.status === 'in_progress') inProgress += 1
    if (REASON_REQUIRED.has(entry.status) && !(typeof entry.reason === 'string' && entry.reason.trim())) {
      errors.push(`stage ${stage.id}: status ${entry.status} needs a reason`)
    }
  }
  if (inProgress > 1) errors.push('more than one stage is in_progress')

  // A stage may only have started when every earlier stage is done.
  contract.stages.forEach((stage, index) => {
    const entry = run.stages[stage.id]
    if (!entry || entry.status === 'pending') return
    for (const earlier of contract.stages.slice(0, index)) {
      const e = run.stages[earlier.id]
      if (e && !contract.done_statuses.includes(e.status)) {
        errors.push(`stage ${stage.id} is ${entry.status} but ${earlier.id} is ${e.status}`)
        break
      }
    }
  })

  for (const name of ['oracle', 'decisions', 'final']) {
    const gate = run.gates?.[name]
    if (!gate) {
      errors.push(`gate ${name} is missing`)
      continue
    }
    if (typeof gate.required !== 'boolean') errors.push(`gate ${name}: required must be true or false`)
    if (typeof gate.file !== 'string' || gate.file === '') errors.push(`gate ${name}: file must be a path`)
  }

  contract.stages.forEach((stage) => {
    if (!stage.gate_after) return
    const name = stage.gate_after
    const status = gateStatus(dir, run, name)
    if (status !== 'missing' && status !== 'invalid' && !contract.gate_statuses.includes(status)) {
      errors.push(`gate ${name}: invalid status ${status}`)
    }
    if (status === 'changes-requested') {
      warnings.push(`gate ${name}: changes were requested; reset to ${stage.rework_to} if those changes should be applied`)
    }
  })

  return { ok: errors.length === 0, errors, warnings }
}

export function next(dir) {
  const contract = loadContract()
  const run = readRun(dir)
  for (const stage of contract.stages) {
    const entry = run.stages[stage.id]
    const status = entry?.status ?? 'pending'
    if (status === 'in_progress') return { state: 'run', stage: stage.id, note: 'resume: the stage was started' }
    if (status === 'pending') return { state: 'run', stage: stage.id }
    if (!contract.done_statuses.includes(status)) {
      return { state: 'blocked', stage: stage.id, reason: `stage ${stage.id} is ${status}: ${entry?.reason ?? 'no reason recorded'}` }
    }
    const name = stage.gate_after
    if (!name) continue
    const gate = gateStatus(dir, run, name)
    if (gate === 'changes-requested') {
      return {
        state: 'rework',
        stage: stage.rework_to,
        gate: name,
        note: `gate ${name} requested changes: read its reviewer comment, run reset --to ${stage.rework_to}, then repeat from there`,
      }
    }
  }
  return { state: 'done' }
}

export function sequence(dir) {
  const contract = loadContract()
  const run = readRun(dir)
  const stages = []
  for (const stage of contract.stages) {
    const entry = run.stages[stage.id]
    const status = entry?.status ?? 'pending'
    if (status === 'in_progress') {
      stages.push(stage.id)
      const stop = { type: 'stage', stage: stage.id, reason: 'stage is already in progress; finish and re-run sequence' }
      return { state: 'run', stages, stop }
    }
    if (status === 'pending') {
      stages.push(stage.id)
      continue
    }
    if (!contract.done_statuses.includes(status)) {
      return { state: 'blocked', stages, stop: { type: 'stage', stage: stage.id, reason: `stage ${stage.id} is ${status}: ${entry?.reason ?? 'no reason recorded'}` } }
    }
    const name = stage.gate_after
    if (!name) continue
    const gate = gateStatus(dir, run, name)
    if (gate === 'changes-requested') {
      return {
        state: 'rework',
        stages,
        stop: { type: 'gate', gate: name, stage: stage.rework_to, reason: `gate ${name} requested changes; reset to ${stage.rework_to}` },
      }
    }
  }
  return { state: stages.length > 0 ? 'run' : 'done', stages, stop: stages.length > 0 ? { type: 'done', reason: 'sequence reaches the end of the slice' } : null }
}

export function reset(dir, toStage) {
  const contract = loadContract()
  const run = readRun(dir)
  const index = contract.stages.findIndex((s) => s.id === toStage)
  if (index === -1) throw new Error(`unknown stage ${toStage}`)
  for (const stage of contract.stages.slice(index)) {
    run.stages[stage.id] = { status: 'pending', reason: null, updated: null }
  }
  fs.writeFileSync(path.join(dir, 'run.json'), JSON.stringify(run, null, 2) + '\n')
  return run
}

export function init(dir, { kind, slice }) {
  const contract = loadContract()
  if (!contract.kinds.includes(kind)) throw new Error(`kind must be one of ${contract.kinds.join(', ')}`)
  if (!/^[a-z0-9][a-z0-9-]*$/.test(slice ?? '')) throw new Error('slice must be lowercase kebab case')
  const file = path.join(dir, 'run.json')
  if (fs.existsSync(file)) throw new Error(`${file} already exists`)
  const run = readJson(path.join(skillRoot, 'templates', 'run.json'))
  run.slice = slice
  run.kind = kind
  run.source = { repo_root: '.', path: '', scope: [], scope_note: '' }
  run.target = { path: '', branch: `conv/${slice}` }
  fs.mkdirSync(path.join(dir, 'gates'), { recursive: true })
  fs.writeFileSync(file, JSON.stringify(run, null, 2) + '\n')
  return run
}

function option(args, name) {
  const index = args.indexOf(name)
  return index === -1 ? undefined : args[index + 1]
}

function usage() {
  console.error(
    'usage: conv-state.mjs init <dir> --kind <kind> --slice <id> | validate <dir> | next <dir> | sequence <dir> | reset <dir> --to <stage>',
  )
  return 1
}

export function main(argv) {
  const [command, dir, ...rest] = argv
  if (!command || !dir) return usage()
  try {
    if (command === 'init') {
      const run = init(dir, { kind: option(rest, '--kind'), slice: option(rest, '--slice') })
      console.log(JSON.stringify({ created: path.join(dir, 'run.json'), slice: run.slice, kind: run.kind }))
      return 0
    }
    if (command === 'validate') {
      const result = validate(dir)
      console.log(JSON.stringify(result, null, 2))
      return result.ok ? 0 : 1
    }
    if (command === 'next') {
      const result = next(dir)
      console.log(JSON.stringify(result, null, 2))
      return result.state === 'blocked' ? 2 : 0
    }
    if (command === 'sequence') {
      const result = sequence(dir)
      console.log(JSON.stringify(result, null, 2))
      return result.state === 'blocked' ? 2 : 0
    }
    if (command === 'reset') {
      const to = option(rest, '--to')
      if (!to) return usage()
      reset(dir, to)
      console.log(JSON.stringify({ reset_from: to }))
      return 0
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
