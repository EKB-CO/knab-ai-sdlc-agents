#!/usr/bin/env node
// Strict backend conversion plan checks. No dependencies.
//
//   node validate-backend-plan.mjs .conversion/<slice>/plan.json
//
// The unit-order script sorts units; this script rejects plans that collapse Spring
// backends into monolithic units or target files outside the layered package layout.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const BACKEND_KINDS = new Set(['node-spring', 'dotnet-spring', 'appian-spring'])
const UNIT_KINDS = new Set([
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
])

const EXPECTED_SEGMENTS = {
  controller: ['web'],
  facade: ['web'],
  middleware: ['web'],
  global: ['web'],
  service: ['service'],
  module: ['service', 'config'],
  repository: ['repository'],
  dto: ['dto'],
  entity: ['entity', 'repository'],
  client: ['client'],
  process: ['process'],
  security: ['security', 'config'],
}

function list(value) {
  return Array.isArray(value) ? value : []
}

function hasTextList(value) {
  return Array.isArray(value) && value.some((item) => typeof item === 'string' && item.trim() !== '')
}

function javaSegments(target) {
  const normalized = target.replaceAll('\\', '/')
  const marker = '/src/main/java/'
  const index = normalized.indexOf(marker)
  if (index === -1) return null
  const after = normalized.slice(index + marker.length).split('/').filter(Boolean)
  return after.length > 1 && after.at(-1)?.endsWith('.java') ? after.slice(0, -1) : null
}

function hasExpectedPackage(unit, target) {
  const segments = javaSegments(`/${target}`)
  if (!segments) return false
  const expected = EXPECTED_SEGMENTS[unit.kind] ?? []
  return expected.some((segment) => segments.includes(segment))
}

/** The class that starts Spring. A business type in its own layer, such as entity/JobApplication.java, is not one. */
function isBootstrap(unit, target) {
  return /Application\.java$/i.test(target) && !hasExpectedPackage(unit, target)
}

function looksCollapsed(unit) {
  const id = String(unit.id ?? '').toLowerCase()
  const bootstrap = list(unit.target_files).some((target) => typeof target === 'string' && isBootstrap(unit, target))
  return (
    /api[-_].*services|services[-_].*api|all[-_]?in[-_]?one|monolith/.test(id) ||
    (bootstrap && /(api|service|controller|repository)/.test(id))
  )
}

export function validateBackendPlan(plan) {
  const problems = []
  const add = (message) => problems.push(message)

  if (!plan || typeof plan !== 'object') return ['plan must be a JSON object']
  if (!BACKEND_KINDS.has(plan.kind)) {
    add(`plan.kind must be a backend conversion kind (${[...BACKEND_KINDS].join(', ')})`)
  }
  if (!Array.isArray(plan.units)) {
    add('plan.units must be a list')
    return problems
  }

  for (const skipped of list(plan.skipped)) {
    const file = String(skipped?.path ?? '')
    if (file === '' || /[*?{}]|\/$/.test(file)) add(`skipped ${file || '<no path>'}: name one file per entry; a pattern or folder hides what is left out`)
    if (typeof skipped?.reason !== 'string' || skipped.reason.trim() === '') add(`skipped ${file || '<no path>'}: a reason is required`)
  }

  const seen = new Set()
  for (const [index, unit] of plan.units.entries()) {
    const prefix = typeof unit?.id === 'string' && unit.id.trim() !== '' ? `unit ${unit.id}` : `unit at index ${index}`
    const skip = Boolean(unit?.skip)

    if (typeof unit?.id !== 'string' || unit.id.trim() === '') add(`${prefix}: id is required`)
    else if (seen.has(unit.id)) add(`${prefix}: duplicate id`)
    else seen.add(unit.id)

    if (typeof unit?.kind !== 'string' || unit.kind.trim() === '') {
      add(`${prefix}: kind is required`)
    } else if (/\s|,|\+/.test(unit.kind)) {
      add(`${prefix}: kind "${unit.kind}" combines multiple concerns; split it into one allowed kind per unit`)
    } else if (!UNIT_KINDS.has(unit.kind)) {
      add(`${prefix}: kind "${unit.kind}" is not allowed for backend Spring units`)
    }

    if (skip) continue

    if (!hasTextList(unit.source_files)) add(`${prefix}: source_files must list the source evidence for the unit`)
    if (!hasTextList(unit.target_files)) add(`${prefix}: target_files must list generated Java files`)
    if (!hasTextList(unit.mapping_rules)) add(`${prefix}: mapping_rules must list matched rule ids`)

    if (looksCollapsed(unit)) {
      add(`${prefix}: looks like a collapsed all-in-one backend unit; split by entity/repository/service/controller/dto`)
    }

    for (const target of list(unit.target_files)) {
      if (typeof target !== 'string' || target.trim() === '') continue
      const normalized = target.replaceAll('\\', '/')
      const absoluteLike = `/${normalized}`
      if (!normalized.endsWith('.java')) add(`${prefix}: target ${target} must be a .java file`)
      if (!absoluteLike.includes('/src/main/java/')) add(`${prefix}: target ${target} must be under src/main/java`)
      if (isBootstrap(unit, normalized)) {
        add(`${prefix}: backend work units must not target Application.java; the scaffold owns the bootstrap class`)
      } else if (UNIT_KINDS.has(unit.kind) && !hasExpectedPackage(unit, normalized)) {
        add(
          `${prefix}: target ${target} is outside the expected package for kind ${unit.kind} (${EXPECTED_SEGMENTS[unit.kind].join(' or ')})`,
        )
      }
    }
  }

  return problems
}

export function main(argv) {
  const file = argv[0]
  if (!file) {
    console.error('usage: validate-backend-plan.mjs <plan.json>')
    return 1
  }
  try {
    const plan = JSON.parse(fs.readFileSync(file, 'utf8'))
    const problems = validateBackendPlan(plan)
    for (const problem of problems) console.error(problem)
    console.log(problems.length === 0 ? 'backend plan ok' : `${problems.length} problem(s)`)
    return problems.length === 0 ? 0 : 3
  } catch (error) {
    console.error(String(error.message ?? error))
    return 1
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
