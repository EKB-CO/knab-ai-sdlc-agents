import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { band, main, parseJacoco, parseLcov, summarize } from './coverage-summary.mjs'

const JACOCO = `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE report PUBLIC "-//JACOCO//DTD Report 1.1//EN" "report.dtd">
<report name="demo">
  <package name="com/acme/service">
    <class name="com/acme/service/Calc" sourcefilename="Calc.java">
      <method name="easy" desc="()I" line="5">
        <counter type="INSTRUCTION" missed="0" covered="4"/>
        <counter type="COMPLEXITY" missed="0" covered="1"/>
      </method>
      <method name="hard" desc="(I)I" line="9">
        <counter type="INSTRUCTION" missed="20" covered="10"/>
        <counter type="BRANCH" missed="6" covered="2"/>
        <counter type="COMPLEXITY" missed="7" covered="2"/>
      </method>
    </class>
    <sourcefile name="Calc.java">
      <line nr="5" mi="0" ci="4" mb="0" cb="0"/>
      <counter type="INSTRUCTION" missed="20" covered="14"/>
      <counter type="BRANCH" missed="6" covered="2"/>
      <counter type="LINE" missed="2" covered="8"/>
    </sourcefile>
  </package>
  <package name="com/acme/web">
    <sourcefile name="Api.java">
      <counter type="LINE" missed="0" covered="10"/>
    </sourcefile>
  </package>
  <counter type="LINE" missed="2" covered="18"/>
</report>`

const LCOV = `SF:src/app/a.ts
DA:1,1
DA:2,0
DA:3,4
BRDA:2,0,0,1
BRDA:2,0,1,-
end_of_record
SF:src/app/b.ts
DA:1,1
end_of_record
`

test('parseJacoco reads per file counters and per method complexity', () => {
  const { files, methods } = parseJacoco(JACOCO)
  assert.deepEqual(files.map((f) => f.file), ['com/acme/service/Calc.java', 'com/acme/web/Api.java'])
  assert.deepEqual(files[0].lines, { covered: 8, total: 10 })
  assert.deepEqual(files[0].branches, { covered: 2, total: 8 })
  assert.deepEqual(files[1].branches, { covered: 0, total: 0 })
  const hard = methods.find((m) => m.method === 'hard')
  assert.equal(hard.complexity, 9)
  assert.equal(hard.coverage, 0.3333)
  // 81 * (2/3)^3 + 9 = 33
  assert.equal(hard.crap, 33)
  assert.equal(methods.find((m) => m.method === 'easy').crap, 1)
})

test('parseLcov counts lines and branches per file', () => {
  const { files } = parseLcov(LCOV)
  assert.deepEqual(files[0].lines, { covered: 2, total: 3 })
  assert.deepEqual(files[0].branches, { covered: 1, total: 2 })
  assert.deepEqual(files[1].branches, { covered: 0, total: 0 })
})

test('the worse of lines and branches decides the band', () => {
  assert.equal(band(0.95, 0.9, 0.85), 'met')
  assert.equal(band(0.9, 0.9, 0.85), 'met')
  assert.equal(band(0.88, 0.9, 0.85), 'below-target')
  assert.equal(band(0.5, 0.9, 0.85), 'soft-rejected')
  assert.equal(band(null, 0.9, 0.85), 'n/a')

  const result = summarize(parseJacoco(JACOCO).files)
  const calc = result.files.find((f) => f.file.endsWith('Calc.java'))
  assert.equal(calc.worst, 0.25)
  assert.equal(calc.band, 'soft-rejected')
  const api = result.files.find((f) => f.file.endsWith('Api.java'))
  assert.equal(api.worst, 1)
  assert.equal(api.band, 'met')
  assert.deepEqual(result.below_target.map((f) => f.file), ['com/acme/service/Calc.java'])
  assert.equal(result.overall.lines.ratio, 0.9)
  assert.equal(result.overall.branches.ratio, 0.25)
  assert.equal(result.overall.worst, 0.25)
})

test('main prints the summary, writes --out, lists CRAP offenders and returns the band as exit code', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'coverage-summary-'))
  const xml = path.join(dir, 'jacoco.xml')
  const lcov = path.join(dir, 'lcov.info')
  const out = path.join(dir, 'coverage.json')
  fs.writeFileSync(xml, JACOCO)
  fs.writeFileSync(lcov, LCOV)
  const log = console.log
  console.log = () => {}
  try {
    assert.equal(main(['--jacoco', xml, '--crap', '--out', out]), 1)
    const written = JSON.parse(fs.readFileSync(out, 'utf8'))
    assert.deepEqual(written.crap.methods.map((m) => m.method), ['hard'])
    assert.equal(main(['--jacoco', xml, '--min', '0.2', '--reject', '0.1']), 0)
    assert.equal(main(['--lcov', lcov, '--min', '0.5', '--reject', '0.4']), 0)
  } finally {
    console.log = log
  }
  const error = console.error
  console.error = () => {}
  try {
    assert.equal(main([]), 2)
    assert.equal(main(['--jacoco', xml, '--min', '0.5', '--reject', '0.9']), 2)
    assert.equal(main(['--jacoco', path.join(dir, 'missing.xml')]), 2)
  } finally {
    console.error = error
  }
})
