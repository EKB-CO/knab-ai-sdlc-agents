#!/usr/bin/env node
// Coverage summary with the conversion bands. No dependencies.
//
//   node coverage-summary.mjs [--jacoco jacocoTestReport.xml] [--lcov lcov.info]
//                             [--min 0.90] [--reject 0.85] [--crap] [--crap-max 8] [--out coverage.json]
//
// Lines and branches are judged separately and the worse one counts. At least --min is "met", at least --reject
// is "below-target", lower is "soft-rejected". --crap lists JaCoCo methods whose CRAP (complexity squared times
// (1 - coverage) cubed, plus complexity) is above --crap-max: an indication; the project's approved measurement decides.
// Exit codes: 0 overall met, 1 below target or soft-rejected, 2 bad usage or input.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const COUNTER = /<counter type="(\w+)" missed="(\d+)" covered="(\d+)"\s*\/>/g

function counters(block) {
  const result = {}
  for (const match of block.matchAll(COUNTER)) {
    result[match[1]] = { covered: Number(match[3]), total: Number(match[2]) + Number(match[3]) }
  }
  return result
}

export function parseJacoco(xml) {
  const files = []
  for (const pkg of xml.matchAll(/<package name="([^"]*)">([\s\S]*?)<\/package>/g)) {
    for (const source of pkg[2].matchAll(/<sourcefile name="([^"]*)">([\s\S]*?)<\/sourcefile>/g)) {
      const c = counters(source[2])
      files.push({
        file: pkg[1] ? `${pkg[1]}/${source[1]}` : source[1],
        lines: c.LINE ?? { covered: 0, total: 0 },
        branches: c.BRANCH ?? { covered: 0, total: 0 },
      })
    }
  }
  const methods = []
  for (const cls of xml.matchAll(/<class name="([^"]*)"[^>]*>([\s\S]*?)<\/class>/g)) {
    for (const method of cls[2].matchAll(/<method name="([^"]*)" desc="([^"]*)"(?: line="(\d+)")?>([\s\S]*?)<\/method>/g)) {
      const c = counters(method[4])
      const complexity = c.COMPLEXITY?.total ?? 0
      if (complexity === 0) continue
      const instructions = c.INSTRUCTION
      const coverage = instructions && instructions.total > 0 ? instructions.covered / instructions.total : 1
      methods.push({
        class: cls[1],
        method: method[1],
        line: method[3] ? Number(method[3]) : null,
        complexity,
        coverage: round(coverage),
        crap: round(complexity ** 2 * (1 - coverage) ** 3 + complexity),
      })
    }
  }
  return { files, methods }
}

export function parseLcov(text) {
  const files = []
  let current = null
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim()
    if (line.startsWith('SF:')) {
      current = { file: line.slice(3), lines: { covered: 0, total: 0 }, branches: { covered: 0, total: 0 } }
    } else if (line.startsWith('DA:') && current) {
      const [, count] = line.slice(3).split(',')
      current.lines.total += 1
      if (Number(count) > 0) current.lines.covered += 1
    } else if (line.startsWith('BRDA:') && current) {
      const taken = line.slice(5).split(',')[3]
      current.branches.total += 1
      if (taken !== '-' && Number(taken) > 0) current.branches.covered += 1
    } else if (line === 'end_of_record' && current) {
      files.push(current)
      current = null
    }
  }
  return { files, methods: [] }
}

function round(value) {
  return Math.round(value * 10000) / 10000
}

function ratio(part) {
  return part.total === 0 ? null : part.covered / part.total
}

function worst(lines, branches) {
  const values = [ratio(lines), ratio(branches)].filter((v) => v !== null)
  return values.length === 0 ? null : Math.min(...values)
}

export function band(value, min, reject) {
  if (value === null) return 'n/a'
  if (value >= min) return 'met'
  if (value >= reject) return 'below-target'
  return 'soft-rejected'
}

export function summarize(files, { min = 0.9, reject = 0.85 } = {}) {
  const total = { lines: { covered: 0, total: 0 }, branches: { covered: 0, total: 0 } }
  const rows = files.map((f) => {
    for (const key of ['lines', 'branches']) {
      total[key].covered += f[key].covered
      total[key].total += f[key].total
    }
    const w = worst(f.lines, f.branches)
    return {
      file: f.file,
      lines: { ...f.lines, ratio: ratio(f.lines) === null ? null : round(ratio(f.lines)) },
      branches: { ...f.branches, ratio: ratio(f.branches) === null ? null : round(ratio(f.branches)) },
      worst: w === null ? null : round(w),
      band: band(w, min, reject),
    }
  })
  const overallWorst = worst(total.lines, total.branches)
  return {
    thresholds: { min, reject },
    overall: {
      lines: { ...total.lines, ratio: ratio(total.lines) === null ? null : round(ratio(total.lines)) },
      branches: { ...total.branches, ratio: ratio(total.branches) === null ? null : round(ratio(total.branches)) },
      worst: overallWorst === null ? null : round(overallWorst),
      band: band(overallWorst, min, reject),
    },
    below_target: rows
      .filter((r) => r.band === 'below-target' || r.band === 'soft-rejected')
      .sort((a, b) => a.worst - b.worst || a.file.localeCompare(b.file)),
    files: rows.sort((a, b) => a.file.localeCompare(b.file)),
  }
}

function option(args, name) {
  const index = args.indexOf(name)
  return index === -1 ? undefined : args[index + 1]
}

export function main(argv) {
  const jacoco = option(argv, '--jacoco')
  const lcov = option(argv, '--lcov')
  const min = Number(option(argv, '--min') ?? 0.9)
  const reject = Number(option(argv, '--reject') ?? 0.85)
  const crapMax = Number(option(argv, '--crap-max') ?? 8)
  if ((!jacoco && !lcov) || Number.isNaN(min) || Number.isNaN(reject) || Number.isNaN(crapMax) || reject > min) {
    console.error('usage: coverage-summary.mjs [--jacoco xml] [--lcov file] [--min 0.90] [--reject 0.85] [--crap] [--crap-max 8] [--out file]')
    return 2
  }
  try {
    const parts = []
    if (jacoco) parts.push(parseJacoco(fs.readFileSync(jacoco, 'utf8')))
    if (lcov) parts.push(parseLcov(fs.readFileSync(lcov, 'utf8')))
    const result = summarize(parts.flatMap((p) => p.files), { min, reject })
    if (argv.includes('--crap')) {
      result.crap = {
        max: crapMax,
        note: 'indication from JaCoCo complexity and instruction coverage; the project approved measurement decides',
        methods: parts
          .flatMap((p) => p.methods)
          .filter((m) => m.crap > crapMax)
          .sort((a, b) => b.crap - a.crap),
      }
    }
    const text = JSON.stringify(result, null, 2) + '\n'
    const out = option(argv, '--out')
    if (out) fs.writeFileSync(out, text)
    console.log(text)
    return result.overall.band === 'met' || result.overall.band === 'n/a' ? 0 : 1
  } catch (error) {
    console.error(String(error.message ?? error))
    return 2
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
