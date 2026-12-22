import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { test } from 'node:test'

import { decide } from './conv-protect-source.mjs'

function repo(run = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'conv-hook-'))
  for (const dir of ['.conversion/shop', 'apps/shop', 'services/shop-java']) fs.mkdirSync(path.join(root, dir), { recursive: true })
  fs.writeFileSync(path.join(root, 'apps/shop/server.js'), '')
  const data = { source: { repo_root: '.', path: 'apps/shop' }, target: { path: 'services/shop-java' }, stages: {}, ...run }
  fs.writeFileSync(path.join(root, '.conversion/shop/run.json'), JSON.stringify(data))
  return root
}

const denied = (cwd, toolName, toolArgs) => decide({ cwd, toolName, toolArgs }).permissionDecision === 'deny'

test('edits in the source are denied, whatever the shape of the arguments', () => {
  const cwd = repo()
  assert.ok(denied(cwd, 'edit', { path: 'apps/shop/server.js' }))
  assert.ok(denied(cwd, 'create', JSON.stringify({ path: path.join(cwd, 'apps/shop/new/file.js') })))
  assert.ok(denied(cwd, 'replace_string_in_file', { filePath: 'services/../apps/shop/server.js' }))
  assert.ok(denied(cwd, 'apply_patch', '*** Begin Patch\n*** Update File: apps/shop/server.js\n'))
  assert.ok(denied(path.join(cwd, 'apps'), 'edit', { path: 'shop/server.js' }))
  assert.equal(decide({ cwd, tool_name: 'Write', tool_input: { file_path: 'apps/shop/server.js' } }).permissionDecision, 'deny')
})

test('reading, the target, the slice state and other folders stay allowed', () => {
  const cwd = repo()
  assert.ok(!denied(cwd, 'view', { path: 'apps/shop/server.js' }))
  assert.ok(!denied(cwd, 'str_replace_editor', { command: 'view', path: 'apps/shop/server.js' }))
  for (const file of ['services/shop-java/A.java', '.conversion/shop/run.json', 'apps/shop-other/a.js', 'README.md']) {
    assert.ok(!denied(cwd, 'edit', { path: file }), file)
  }
  assert.deepEqual(decide({ cwd: os.tmpdir(), toolName: 'edit', toolArgs: { path: 'x' } }), {})
})

test('a finished slice no longer protects its source; a target inside the source can be written', () => {
  const finished = repo({ stages: { report: { status: 'passed' } } })
  assert.ok(!denied(finished, 'edit', { path: 'apps/shop/server.js' }))
  const whole = repo({ source: { repo_root: '.', path: '.' } })
  assert.ok(denied(whole, 'edit', { path: 'apps/shop/server.js' }))
  assert.ok(!denied(whole, 'create', { path: 'services/shop-java/A.java' }))
  assert.ok(!denied(whole, 'create', { path: 'conversion.profile.yaml' }))
})

test('the script prints one JSON object and fails on input it cannot read', () => {
  const script = fileURLToPath(new URL('./conv-protect-source.mjs', import.meta.url))
  const run = (input) => spawnSync('node', [script], { input, encoding: 'utf8' })
  const event = { cwd: repo(), toolName: 'edit', toolArgs: { path: 'apps/shop/server.js' } }
  assert.equal(JSON.parse(run(JSON.stringify(event)).stdout).permissionDecision, 'deny')
  assert.notEqual(run('not json').status, 0)
})
