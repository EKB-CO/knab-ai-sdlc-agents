#!/usr/bin/env node
// State helper for a conversion slice (.conversion/<slice>/run.json). No dependencies.
// validate, next and sequence also accept the folder of a whole application (app.json, see app-backlog.mjs).
//
//   node conv-state.mjs init <slice dir> --kind <kind> --slice <id>
//   node conv-state.mjs close <slice dir> <stage> --status <status> [--reason <text>]
//   node conv-state.mjs validate <slice dir>
//   node conv-state.mjs next <slice dir>
//   node conv-state.mjs sequence <slice dir>
//   node conv-state.mjs reset <slice dir> --to <stage>
//
// A stage counts as done only with its evidence: outputs and checkpoint exist, replay results belong to the current
// target code, and every remaining difference is explained in decisions.md under "## Accepted differences".
//
// Exit codes: 0 ok (validate), run, rework, done (next); 1 problems or bad usage; 2 blocked (next).
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

import { backlogProblems, isApp, nextInApp } from './app-backlog.mjs'
import { checkLedger } from './logic-ledger.mjs'
import { targetDigest } from './target-digest.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const skillRoot = path.resolve(here, '..')
// The Spring checks belong to the java-spring-conversion skill, installed next to this one. Frontend slices work without it.
const springCheck = path.resolve(skillRoot, '../java-spring-conversion/scripts/validate-spring-structure.mjs')
const { validateSpringStructure } = fs.existsSync(springCheck) ? await import(pathToFileURL(springCheck).href) : {}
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

/** Folder of the converted code. `target.path` is relative to the repository that holds .conversion/<slice>. */
export function targetDir(dir, run) {
  const target = run.target?.path
  if (typeof target !== 'string' || target === '' || target.startsWith('<')) return null
  return path.resolve(dir, '..', '..', target)
}

function hasContent(file) {
  if (!fs.existsSync(file)) return false
  const stat = fs.statSync(file)
  if (!stat.isDirectory()) return stat.size > 0
  return fs.readdirSync(file).some((name) => name !== '.gitkeep' && hasContent(path.join(file, name)))
}

/** Ids explained in decisions.md: lines `- \`id\`: reason` under the heading "Accepted differences". */
export function acceptedDifferences(dir) {
  const file = path.join(dir, 'decisions.md')
  const accepted = new Set()
  if (!fs.existsSync(file)) return accepted
  let inside = false
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const heading = /^(#{1,6})\s+(.*?)\s*$/.exec(line)
    if (heading) inside = /^accepted differences$/i.test(heading[2])
    const entry = inside && /^\s*[-*]\s+`([^`]+)`\s*:\s*\S/.exec(line)
    if (entry) accepted.add(entry[1])
  }
  return accepted
}

function replayProblems(dir, run, folder) {
  const errors = []
  const base = path.join(dir, folder)
  const names = fs.existsSync(base) ? fs.readdirSync(base).filter((name) => name.endsWith('.json')).sort() : []
  const target = targetDir(dir, run)
  const digest = target && targetDigest(target)
  const accepted = acceptedDifferences(dir)
  let results = 0
  for (const name of names) {
    let data
    try {
      data = readJson(path.join(base, name))
    } catch {
      errors.push(`${folder}/${name} is not valid JSON`)
      continue
    }
    const found = data?.failures ?? data?.differences
    if (!Array.isArray(found)) continue
    results += 1
    if (!data.target_digest) errors.push(`${folder}/${name} has no target_digest, so nobody can tell which code it tested`)
    else if (data.target_digest !== digest) errors.push(`${folder}/${name} tested older target code: run it again`)
    const open = [...new Set(found.map((item) => String(item?.id ?? '<no id>')))].filter((id) => !accepted.has(id))
    if (open.length > 0) {
      const more = open.length > 5 ? ` and ${open.length - 5} more` : ''
      errors.push(`${folder}/${name}: differences without an explanation in decisions.md: ${open.slice(0, 5).join(', ')}${more}`)
    }
  }
  if (results === 0) errors.push(`${folder}/ has no result file (*.json with "failures" or "differences")`)
  return errors
}

/** A .NET original is never started, so its contract says where each exchange comes from. Derived ones are only a warning. */
function contractProblems(dir, status) {
  const file = path.join(dir, 'oracle', 'contract.json')
  if (!fs.existsSync(file)) return ['oracle/contract.json is missing']
  let exchanges
  try {
    exchanges = readJson(file)?.exchanges
  } catch {
    return ['oracle/contract.json is not valid JSON']
  }
  if (!Array.isArray(exchanges) || exchanges.length === 0) return ['oracle/contract.json has no exchanges']
  const errors = []
  for (const { id, evidence } of exchanges) {
    if (!['har', 'live', 'code'].includes(evidence?.from)) errors.push(`oracle/contract.json ${id}: evidence.from must be har, live or code`)
    else if (evidence.from === 'code' && !(evidence.refs?.length > 0)) errors.push(`oracle/contract.json ${id}: evidence.refs must name the code it was derived from`)
  }
  const derived = exchanges.filter((one) => one.evidence?.from === 'code').length
  if (derived > 0 && status === 'passed') {
    errors.push(`oracle/contract.json: ${derived} of ${exchanges.length} exchanges are derived from code, not observed: close the stage as warned (derived-contract)`)
  }
  return firstOf(errors, 'conv-state.mjs validate after repairing these')
}

const firstOf = (problems, command) => (problems.length > 10 ? [...problems.slice(0, 10), `and ${problems.length - 10} more: run ${command}`] : problems)

/** Structure and style of a Spring target. */
function structureProblems(dir, run) {
  if (!validateSpringStructure) return ['the Spring structure check is not available: install the java-spring-conversion skill next to convert']
  const target = targetDir(dir, run)
  return target && targetDigest(target) ? firstOf(validateSpringStructure(target), 'validate-spring-structure.mjs') : []
}

/** Source logic that has no place, no unit or no proof yet. */
function ledgerProblems(dir, stage) {
  try {
    return firstOf(checkLedger(dir, stage), `logic-ledger.mjs check --stage ${stage}`)
  } catch (error) {
    return [`logic ledger: ${error.message ?? error}`]
  }
}

/**
 * What is missing before a finished stage can be believed. `current` holds the stages whose evidence is also checked
 * against the code as it is now (see currentEvidence).
 */
export function evidenceProblems(dir, run, stage, { current = new Set() } = {}) {
  const status = run.stages?.[stage.id]?.status
  if (status === 'skipped') return stage.required ? ['this stage cannot be skipped'] : []
  if (status !== 'passed' && status !== 'warned') return []
  const errors = []
  if (stage.id === 'intake' && /-spring$/.test(run.kind)) {
    if (!['app', 'part'].includes(run.source?.mode)) errors.push('source.mode must be app or part')
    else if (run.source.mode === 'part' && !(run.source.scope?.length > 0)) errors.push('source.scope is empty: list the files of this part')
  }
  for (const output of stage.outputs ?? []) {
    if (output === 'target/') {
      const target = targetDir(dir, run)
      if (!target) errors.push('target.path is empty in run.json')
      else if (!targetDigest(target)) errors.push(`target folder ${run.target.path} is missing or empty`)
    } else if (!hasContent(path.join(dir, output))) errors.push(`output ${output} is missing or empty`)
  }
  if (stage.id === 'oracle' && run.kind === 'dotnet-spring') errors.push(...contractProblems(dir, status))
  const name = stage.gate_after
  if (name && !(stage.gate_optional && run.gates?.[name]?.required !== true)) {
    const gate = gateStatus(dir, run, name)
    if (gate === 'missing') errors.push(`checkpoint gates/${name}.md is missing`)
    if (gate === 'invalid') errors.push(`checkpoint gates/${name}.md has no status`)
  }
  if (current.has(`replay:${stage.id}`)) errors.push(...replayProblems(dir, run, stage.replay_evidence))
  if (current.has(`ledger:${stage.id}`)) errors.push(...ledgerProblems(dir, stage.id))
  if (current.has(`structure:${stage.id}`)) errors.push(...structureProblems(dir, run))
  return errors
}

/** The last finished stage with this key, unless a later stage has started: it changes the code on purpose. */
function lastWith(contract, run, key) {
  const having = contract.stages.filter((s) => s[key])
  const last = having.filter((s) => ['passed', 'warned'].includes(run.stages?.[s.id]?.status)).pop()
  if (!last) return null
  if (last === having[having.length - 1]) return last.id
  const later = contract.stages.slice(contract.stages.indexOf(last) + 1)
  return later.every((s) => (run.stages?.[s.id]?.status ?? 'pending') === 'pending') ? last.id : null
}

/** Which checks of which stages must hold for the current code, as `<check>:<stage>`. */
function currentEvidence(contract, run) {
  const current = new Set([`replay:${lastWith(contract, run, 'replay_evidence')}`])
  if (/-spring$/.test(run.kind)) {
    current.add(`structure:${lastWith(contract, run, 'structure_check')}`)
    current.add(`ledger:${lastWith(contract, run, 'ledger_check')}`)
  }
  return current
}

export function validate(dir) {
  if (isApp(dir)) {
    const errors = backlogProblems(dir)
    return { ok: errors.length === 0, errors, warnings: [] }
  }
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

  const current = currentEvidence(contract, run)
  for (const stage of contract.stages) {
    for (const problem of evidenceProblems(dir, run, stage, { current })) errors.push(`stage ${stage.id}: ${problem}`)
  }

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
  if (isApp(dir)) return nextInApp(dir)
  const contract = loadContract()
  const run = readRun(dir)
  const current = currentEvidence(contract, run)
  for (const stage of contract.stages) {
    const entry = run.stages[stage.id]
    const status = entry?.status ?? 'pending'
    if (status === 'in_progress') return { state: 'run', stage: stage.id, note: 'resume: the stage was started' }
    if (status === 'pending') return { state: 'run', stage: stage.id }
    if (!contract.done_statuses.includes(status)) {
      return { state: 'blocked', stage: stage.id, reason: `stage ${stage.id} is ${status}: ${entry?.reason ?? 'no reason recorded'}` }
    }
    const name = stage.gate_after
    const gate = name ? gateStatus(dir, run, name) : null
    if (gate === 'changes-requested') {
      return {
        state: 'rework',
        stage: stage.rework_to,
        gate: name,
        note: `gate ${name} requested changes: read its reviewer comment, run reset --to ${stage.rework_to}, then repeat from there`,
      }
    }
    const problems = evidenceProblems(dir, run, stage, { current })
    if (problems.length > 0) {
      return { state: 'blocked', stage: stage.id, reason: `stage ${stage.id} is ${status} without evidence: ${problems.join('; ')}` }
    }
  }
  return { state: 'done' }
}

export function sequence(dir) {
  if (isApp(dir)) return nextInApp(dir)
  const contract = loadContract()
  const run = readRun(dir)
  const current = currentEvidence(contract, run)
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
    const gate = name ? gateStatus(dir, run, name) : null
    if (gate === 'changes-requested') {
      return {
        state: 'rework',
        stages,
        stop: { type: 'gate', gate: name, stage: stage.rework_to, reason: `gate ${name} requested changes; reset to ${stage.rework_to}` },
      }
    }
    const problems = evidenceProblems(dir, run, stage, { current })
    if (problems.length > 0) {
      return { state: 'blocked', stages, stop: { type: 'evidence', stage: stage.id, reason: problems.join('; ') } }
    }
  }
  return { state: stages.length > 0 ? 'run' : 'done', stages, stop: stages.length > 0 ? { type: 'done', reason: 'sequence reaches the end of the slice' } : null }
}

/** Sets the status of a stage, unless the run would be invalid with it: then nothing is written. */
export function close(dir, stageId, { status, reason = null }) {
  const contract = loadContract()
  if (!contract.stages.some((s) => s.id === stageId)) throw new Error(`unknown stage ${stageId}`)
  if (!contract.statuses.includes(status) || status === 'pending' || status === 'in_progress') {
    throw new Error('--status must be passed, warned, failed, skipped or blocked')
  }
  const file = path.join(dir, 'run.json')
  const before = fs.readFileSync(file, 'utf8')
  const run = JSON.parse(before)
  run.stages[stageId] = { status, reason, updated: new Date().toISOString() }
  fs.writeFileSync(file, JSON.stringify(run, null, 2) + '\n')
  const result = validate(dir)
  if (!result.ok) fs.writeFileSync(file, before)
  return result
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
    'usage: conv-state.mjs init <dir> --kind <kind> --slice <id> | close <dir> <stage> --status <status> [--reason <text>] | validate <dir> | next <dir> | sequence <dir> | reset <dir> --to <stage>',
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
    if (command === 'close') {
      const status = option(rest, '--status')
      if (!rest[0] || rest[0].startsWith('--') || !status) return usage()
      const result = close(dir, rest[0], { status, reason: option(rest, '--reason') ?? null })
      console.log(JSON.stringify({ closed: result.ok, stage: rest[0], ...result }, null, 2))
      return result.ok ? 0 : 1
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
