#!/usr/bin/env node
// Dependency order of conversion work units. No dependencies.
//
//   node unit-order.mjs <plan.json> [--write] [--strict] [--phases kind,kind,...]
//
// Reads { kind, units: [{ id, kind, source_files, depends_on, skip? }] }. Units come out dependencies first; ties
// are broken by phase (utilities before pages, entities before controllers), then by source path, then by id.
// A cycle is broken at the unit with the lowest phase and reported. With --write the order is stored in plan.json.
// Exit codes: 0 ok, 1 invalid input or usage, 3 with --strict when cycles, unknown kinds or missing dependencies exist.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const PHASES = {
  frontend: ['module', 'api', 'store', 'hook', 'component', 'page', 'routing'],
  'appian-ui': ['module', 'api', 'store', 'hook', 'interface', 'component', 'record-view', 'task-form', 'page', 'routing'],
  backend: [
    'entity',
    'dto',
    'repository',
    'module',
    'client',
    'service',
    'process',
    'middleware',
    'security',
    'controller',
    'facade',
    'global',
  ],
}

const FAMILY = {
  'react-angular': 'frontend',
  'appian-angular': 'appian-ui',
  'node-spring': 'backend',
  'dotnet-spring': 'backend',
  'appian-spring': 'backend',
}

function compareKeys(a, b) {
  return a.resource - b.resource || a.phase - b.phase || a.path.localeCompare(b.path) || a.id.localeCompare(b.id)
}

/** Strongly connected components (Tarjan) of the subgraph `nodes`; edges are unit -> dependency. */
function components(nodes, deps) {
  const index = new Map()
  const low = new Map()
  const onStack = new Set()
  const stack = []
  const result = []
  let counter = 0
  const visit = (v) => {
    index.set(v, counter)
    low.set(v, counter)
    counter += 1
    stack.push(v)
    onStack.add(v)
    for (const w of deps.get(v) ?? []) {
      if (!nodes.has(w)) continue
      if (!index.has(w)) {
        visit(w)
        low.set(v, Math.min(low.get(v), low.get(w)))
      } else if (onStack.has(w)) {
        low.set(v, Math.min(low.get(v), index.get(w)))
      }
    }
    if (low.get(v) === index.get(v)) {
      const component = []
      let w
      do {
        w = stack.pop()
        onStack.delete(w)
        component.push(w)
      } while (w !== v)
      result.push(component)
    }
  }
  for (const v of [...nodes].sort()) {
    if (!index.has(v)) visit(v)
  }
  return result
}

/** Position of each resource: shared first, then a resource after the ones that it depends on. */
function resourceRanks(units) {
  const resourceOf = new Map(units.map((u) => [u.id, u.resource ?? '']))
  const deps = new Map([...resourceOf.values()].map((r) => [r, new Set()]))
  for (const unit of units) {
    for (const dep of unit.depends_on ?? []) {
      if (resourceOf.has(dep) && resourceOf.get(dep) !== (unit.resource ?? '')) deps.get(unit.resource ?? '').add(resourceOf.get(dep))
    }
  }
  const sorted = components(new Set(deps.keys()), deps).flat().filter((r) => r !== 'shared')
  return new Map(['shared', ...sorted].map((r, rank) => [r, rank]))
}

export function orderUnits(plan, { phases } = {}) {
  if (!plan || !Array.isArray(plan.units)) throw new Error('plan.units must be a list')
  const list = phases ?? PHASES[FAMILY[plan.kind]] ?? []
  const skipped = []
  const units = []
  const seen = new Set()
  for (const unit of plan.units) {
    if (typeof unit?.id !== 'string' || unit.id === '') throw new Error('every unit needs an id')
    if (seen.has(unit.id)) throw new Error(`duplicate unit id ${unit.id}`)
    seen.add(unit.id)
    if (unit.skip) skipped.push(unit.id)
    else units.push(unit)
  }
  const ids = new Set(units.map((u) => u.id))
  const unknownKinds = []
  const missing = []
  const ranks = resourceRanks(units)
  const keyOf = new Map()
  const deps = new Map()
  for (const unit of units) {
    let phase = list.indexOf(unit.kind)
    if (phase === -1) {
      phase = list.length
      unknownKinds.push({ unit: unit.id, kind: unit.kind ?? null })
    }
    keyOf.set(unit.id, { resource: ranks.get(unit.resource ?? ''), phase, path: String(unit.source_files?.[0] ?? ''), id: unit.id })
    const own = new Set()
    for (const dep of unit.depends_on ?? []) {
      if (dep === unit.id) continue
      if (ids.has(dep)) own.add(dep)
      else missing.push({ unit: unit.id, dependency: dep })
    }
    deps.set(unit.id, own)
  }

  const placed = new Set()
  const order = []
  const cycles = []
  let remaining = new Set(ids)
  while (remaining.size > 0) {
    const ready = [...remaining].filter((id) => [...deps.get(id)].every((d) => placed.has(d)))
    let pick
    if (ready.length > 0) {
      pick = ready.sort((a, b) => compareKeys(keyOf.get(a), keyOf.get(b)))[0]
    } else {
      // Stuck: every source component of what is left is a cycle. Break the one with the cheapest unit.
      const byKey = (x, y) => compareKeys(keyOf.get(x), keyOf.get(y))
      const sources = components(remaining, deps)
        .filter((component) => {
          const members = new Set(component)
          return component.every((id) => [...deps.get(id)].every((d) => members.has(d) || placed.has(d)))
        })
        .map((component) => component.slice().sort(byKey))
      sources.sort((a, b) => byKey(a[0], b[0]))
      const cycle = sources[0]
      cycles.push(cycle)
      pick = cycle[0]
    }
    placed.add(pick)
    order.push(pick)
    remaining.delete(pick)
  }
  return { order, cycles, unknown_kinds: unknownKinds, missing_dependencies: missing, skipped }
}

export function main(argv) {
  const args = argv.filter((a) => !a.startsWith('--'))
  const file = args[0]
  if (!file) {
    console.error('usage: unit-order.mjs <plan.json> [--write] [--strict] [--phases kind,kind,...]')
    return 1
  }
  const phasesIndex = argv.indexOf('--phases')
  const phases = phasesIndex === -1 ? undefined : String(argv[phasesIndex + 1] ?? '').split(',').filter(Boolean)
  try {
    const plan = JSON.parse(fs.readFileSync(file, 'utf8'))
    const result = orderUnits(plan, { phases })
    if (argv.includes('--write')) {
      plan.order = result.order
      fs.writeFileSync(file, JSON.stringify(plan, null, 2) + '\n')
    }
    console.log(JSON.stringify(result, null, 2))
    const problems = result.cycles.length + result.unknown_kinds.length + result.missing_dependencies.length
    return argv.includes('--strict') && problems > 0 ? 3 : 0
  } catch (error) {
    console.error(String(error.message ?? error))
    return 1
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
