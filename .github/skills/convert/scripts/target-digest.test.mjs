import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { targetDigest } from './target-digest.mjs'

function project(files) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'target-digest-'))
  for (const [name, text] of Object.entries(files)) {
    fs.mkdirSync(path.dirname(path.join(dir, name)), { recursive: true })
    fs.writeFileSync(path.join(dir, name), text)
  }
  return dir
}

test('code changes change the digest; build output and dependencies do not', () => {
  const dir = project({ 'build.gradle.kts': 'x', 'src/A.java': 'class A {}' })
  const before = targetDigest(dir)
  for (const name of ['build/libs/app.jar', '.gradle/cache']) {
    fs.mkdirSync(path.dirname(path.join(dir, name)), { recursive: true })
    fs.writeFileSync(path.join(dir, name), 'out')
  }
  assert.equal(targetDigest(dir), before)
  fs.writeFileSync(path.join(dir, 'src/A.java'), 'class A { int x; }')
  assert.notEqual(targetDigest(dir), before)
})

test('a package named build inside the sources counts as code', () => {
  const dir = project({ 'build.gradle': 'x', 'src/build/A.java': 'a' })
  const before = targetDigest(dir)
  fs.writeFileSync(path.join(dir, 'src/build/A.java'), 'b')
  assert.notEqual(targetDigest(dir), before)
})

test('a missing or empty folder has no digest', () => {
  assert.equal(targetDigest(project({})), null)
  assert.equal(targetDigest('/no/such/folder'), null)
})
