#!/usr/bin/env node
// Checks that every number in the report summary is a measured value from metrics.json. No dependencies.
//
//   node check-report-numbers.mjs <report.md> <metrics.json> [--allow 21,3]
//
// Only the text between <!-- summary --> and <!-- /summary --> is checked. Numbers inside code spans, links,
// ISO dates, identifiers such as AC12 and list markers are ignored. A ratio in metrics (0 to 1) may also be written
// as a percentage. 100% is always allowed. Tolerance 0.051. Exit codes: 0 ok, 1 a number is not measured or bad input.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const TOLERANCE = 0.051
const SUMMARY = /<!--\s*summary\s*-->([\s\S]*?)<!--\s*\/summary\s*-->/i

export function metricNumbers(metrics) {
  const values = []
  const walk = (node) => {
    if (typeof node === 'number' && Number.isFinite(node)) values.push(node)
    else if (typeof node === 'string' && /^-?\d+(\.\d+)?$/.test(node.trim())) values.push(Number(node))
    else if (Array.isArray(node)) node.forEach(walk)
    else if (node !== null && typeof node === 'object') Object.values(node).forEach(walk)
  }
  walk(metrics)
  return values
}

function clean(line) {
  return line
    .replace(/`[^`]*`/g, ' ')
    .replace(/\]\([^)]*\)/g, ']')
    .replace(/\d{4}-\d{2}-\d{2}(T[\d:.]+Z?)?/g, ' ')
    .replace(/^\s*(\d+[.)]|[-*+])\s+/, '')
}

export function extractNumbers(text) {
  const found = []
  text.split(/\r?\n/).forEach((original, index) => {
    const line = clean(original)
    for (const match of line.matchAll(/(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?%?(?![\w])|(?<![\w.])-?\d+(?:[.,]\d+)?%?(?![\w])/g)) {
      const raw = match[0]
      const percent = raw.endsWith('%')
      let body = raw.replace('%', '')
      body = /^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(body) ? body.replace(/,/g, '') : body.replace(',', '.')
      found.push({ raw, value: Number(body), percent, line: index + 1, context: original.trim() })
    }
  })
  return found
}

export function check(reportText, metrics, { allow = [] } = {}) {
  const match = SUMMARY.exec(reportText)
  if (!match) return { ok: false, error: 'summary markers <!-- summary --> and <!-- /summary --> are missing', checked: 0, invalid: [] }
  const before = reportText.slice(0, match.index).split(/\r?\n/).length - 1
  const measured = metricNumbers(metrics)
  const candidates = new Set([...measured, ...measured.filter((v) => Math.abs(v) <= 1).map((v) => v * 100), ...allow])
  const matches = (value) => [...candidates].some((c) => Math.abs(c - value) <= TOLERANCE)
  const invalid = []
  const numbers = extractNumbers(match[1])
  for (const n of numbers) {
    if (n.percent && n.value === 100) continue
    if (!matches(n.value)) invalid.push({ value: n.raw, line: n.line + before, context: n.context })
  }
  return { ok: invalid.length === 0, checked: numbers.length, invalid }
}

export function main(argv) {
  const files = []
  let allow = []
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--allow') allow = String(argv[(i += 1)] ?? '').split(',').filter(Boolean).map(Number)
    else files.push(argv[i])
  }
  if (files.length !== 2 || allow.some((n) => Number.isNaN(n))) {
    console.error('usage: check-report-numbers.mjs <report.md> <metrics.json> [--allow 21,3]')
    return 1
  }
  try {
    const result = check(fs.readFileSync(files[0], 'utf8'), JSON.parse(fs.readFileSync(files[1], 'utf8')), { allow })
    console.log(JSON.stringify(result, null, 2))
    return result.ok ? 0 : 1
  } catch (error) {
    console.error(String(error.message ?? error))
    return 1
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2))
}
