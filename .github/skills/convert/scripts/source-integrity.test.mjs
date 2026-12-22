import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { checkFingerprint, collectFiles, main, readStatus, writeFingerprint } from './source-integrity.mjs'

function workspace() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'source-integrity-'))
  const source = path.join(root, 'source')
  const slice = path.join(root, '.conversion', 'demo')
  fs.mkdirSync(path.join(source, 'src'), { recursive: true })
  fs.mkdirSync(slice, { recursive: true })
  fs.writeFileSync(path.join(source, 'src', 'app.ts'), 'console.log("ok")\n')
  fs.writeFileSync(path.join(source, 'package.json'), '{"name":"demo"}\n')
  return { root, source, slice }
}

test('write creates a fingerprint artifact and status summarizes it', () => {
  const { source, slice } = workspace()
  const result = writeFingerprint(slice, source)
  assert.equal(result.files, 2)
  assert.equal(fs.existsSync(path.join(slice, 'source-fingerprint.json')), true)

  const status = readStatus(slice)
  assert.equal(status.summary.files, 2)
  assert.equal(status.summary.root_sha256.length, 64)
})

test('check returns clean for unchanged source', () => {
  const { source, slice } = workspace()
  writeFingerprint(slice, source)
  const result = checkFingerprint(slice, source)
  assert.equal(result.clean, true)
  assert.deepEqual(result.added, [])
  assert.deepEqual(result.removed, [])
  assert.deepEqual(result.changed, [])
})

test('check reports changed, added and removed files', () => {
  const { source, slice } = workspace()
  writeFingerprint(slice, source)
  fs.writeFileSync(path.join(source, 'src', 'app.ts'), 'console.log("changed")\n')
  fs.writeFileSync(path.join(source, 'src', 'new.ts'), 'export const x = 1\n')
  fs.rmSync(path.join(source, 'package.json'))

  const result = checkFingerprint(slice, source)
  assert.equal(result.clean, false)
  assert.deepEqual(result.changed, ['src/app.ts'])
  assert.deepEqual(result.added, ['src/new.ts'])
  assert.deepEqual(result.removed, ['package.json'])
})

test('ignored generated directories do not affect the fingerprint', () => {
  const { source, slice } = workspace()
  fs.mkdirSync(path.join(source, 'node_modules', 'dep'), { recursive: true })
  fs.writeFileSync(path.join(source, 'node_modules', 'dep', 'index.js'), 'module.exports = 1\n')
  fs.mkdirSync(path.join(source, 'dist'), { recursive: true })
  fs.writeFileSync(path.join(source, 'dist', 'bundle.js'), 'generated\n')

  const files = collectFiles(source)
  assert.deepEqual(files.map((file) => file.path), ['package.json', 'src/app.ts'])

  writeFingerprint(slice, source)
  fs.writeFileSync(path.join(source, 'node_modules', 'dep', 'index.js'), 'module.exports = 2\n')
  fs.writeFileSync(path.join(source, 'dist', 'bundle.js'), 'changed generated\n')
  assert.equal(checkFingerprint(slice, source).clean, true)
})

test('business folders with the name of a build folder are part of the fingerprint', () => {
  const { source, slice } = workspace()
  const add = (rel) => {
    fs.mkdirSync(path.dirname(path.join(source, rel)), { recursive: true })
    fs.writeFileSync(path.join(source, rel), 'x\n')
  }
  for (const rel of ['src/coverage/rules.ts', 'src/target/goal.ts', 'src/web/package.json']) add(rel)
  // Real build output: next to a project file, or outside src.
  for (const rel of ['src/web/coverage/report.js', 'src/web/build/app.js', 'coverage/report.js', 'target/app.jar', 'src/dist/app.js']) add(rel)
  assert.deepEqual(collectFiles(source).map((f) => f.path), ['package.json', 'src/app.ts', 'src/coverage/rules.ts', 'src/target/goal.ts', 'src/web/package.json'])

  writeFingerprint(slice, source)
  fs.writeFileSync(path.join(source, 'src/coverage/rules.ts'), 'changed\n')
  assert.deepEqual(checkFingerprint(slice, source).changed, ['src/coverage/rules.ts'])
  assert.deepEqual(collectFiles(path.join(source, 'src')).filter((f) => f.path.startsWith('coverage/')).length, 1)
})

test('main returns 0 for clean checks, 2 for drift and 1 for bad usage', () => {
  const { source, slice } = workspace()
  const log = console.log
  const error = console.error
  console.log = () => {}
  console.error = () => {}
  try {
    assert.equal(main(['write', slice, '--source', source]), 0)
    assert.equal(main(['check', slice, '--source', source]), 0)
    fs.writeFileSync(path.join(source, 'src', 'app.ts'), 'drift\n')
    assert.equal(main(['check', slice, '--source', source]), 2)
    assert.equal(main(['status', slice]), 0)
    assert.equal(main(['write', slice]), 1)
    assert.equal(main(['check', path.join(slice, 'missing'), '--source', source]), 1)
  } finally {
    console.log = log
    console.error = error
  }
})
