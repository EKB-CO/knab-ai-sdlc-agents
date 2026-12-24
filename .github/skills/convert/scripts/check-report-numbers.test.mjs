import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { check, extractNumbers, main, metricNumbers } from './check-report-numbers.mjs'

const METRICS = {
  sections: {
    conversion: { units_total: 12, units_done: 11, units_needs_human: 1 },
    tests: { coverage_lines_after: 0.91, criteria_proven: 31, criteria_total: 34, coverage_lines_before: null },
    process: { note: 'repair rounds', rounds: '14' },
  },
}

const report = (summary) => `# Report\n\nOn 2026-12-14 we ran 99 things.\n\n<!-- summary -->\n${summary}\n<!-- /summary -->\n\nAfter: 77 outside.\n`

test('metricNumbers walks objects, arrays and numeric strings', () => {
  assert.deepEqual(metricNumbers({ a: 1, b: [2, { c: '3' }], d: 'x', e: null }).sort(), [1, 2, 3])
})

test('extractNumbers skips code spans, links, dates, list markers and identifiers', () => {
  const found = extractNumbers(
    ['1. Done 11 of 12 units, AC12 and `Java 21` stay.', '- See [the log](http://x/42) from 2026-12-14T10:00:00Z.', 'Coverage 91.5% and 1,200 files.'].join('\n'),
  )
  assert.deepEqual(found.map((n) => n.raw), ['11', '12', '91.5%', '1,200'])
  assert.equal(found[3].value, 1200)
})

test('numbers that are measured pass, including ratios written as percentages', () => {
  const result = check(report('- 11 of 12 units converted, 1 needs attention.\n- Line coverage 91%, 31 of 34 criteria proven.\n- 14 repair rounds.\nNeeds attention: 1 unit.'), METRICS)
  assert.equal(result.ok, true)
  assert.equal(result.invalid.length, 0)
})

test('a number that is not in metrics fails, with its line and context', () => {
  const result = check(report('- 11 of 12 units, coverage 95%.\n- 40 tests written.'), METRICS)
  assert.equal(result.ok, false)
  assert.deepEqual(result.invalid.map((i) => i.value), ['95%', '40'])
  assert.equal(result.invalid[1].line, 7)
  assert.match(result.invalid[1].context, /40 tests/)
})

test('100% is always allowed and --allow adds numbers', () => {
  assert.equal(check(report('- 100% of listed gates ran, Java 21.'), METRICS, { allow: [21] }).ok, true)
  assert.equal(check(report('- Java 21.'), METRICS).ok, false)
})

test('numbers outside the summary are ignored; missing markers are an error', () => {
  assert.equal(check(report('- 11 units.'), METRICS).ok, true)
  const missing = check('# Report\n12 units\n', METRICS)
  assert.equal(missing.ok, false)
  assert.match(missing.error, /summary markers/)
})

test('main reads files and returns the exit code', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'report-numbers-'))
  const md = path.join(dir, 'report.md')
  const json = path.join(dir, 'metrics.json')
  fs.writeFileSync(json, JSON.stringify(METRICS))
  fs.writeFileSync(md, report('- 12 units.'))
  const log = console.log
  console.log = () => {}
  try {
    assert.equal(main([md, json]), 0)
    fs.writeFileSync(md, report('- 13 units.'))
    assert.equal(main([md, json]), 1)
    assert.equal(main([md, json, '--allow', '13']), 0)
  } finally {
    console.log = log
  }
  const error = console.error
  console.error = () => {}
  try {
    assert.equal(main([md]), 1)
    assert.equal(main([md, path.join(dir, 'missing.json')]), 1)
  } finally {
    console.error = error
  }
})
