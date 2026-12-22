import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { init, loadContract, main, next, parseFrontmatter, reset, sequence, validate } from './conv-state.mjs'

function slice() {
  const dir = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'conv-state-')), 'demo')
  init(dir, { kind: 'react-angular', slice: 'demo' })
  return dir
}

function edit(dir, change) {
  const file = path.join(dir, 'run.json')
  const run = JSON.parse(fs.readFileSync(file, 'utf8'))
  change(run)
  fs.writeFileSync(file, JSON.stringify(run, null, 2))
}

function passUpTo(dir, stageId) {
  const ids = loadContract().stages.map((s) => s.id)
  edit(dir, (run) => {
    for (const id of ids) {
      run.stages[id] = { status: 'passed', reason: null, updated: null }
      if (id === stageId) break
    }
  })
}

function writeGate(dir, name, status) {
  fs.mkdirSync(path.join(dir, 'gates'), { recursive: true })
  fs.writeFileSync(path.join(dir, 'gates', `${name}.md`), `---\ngate: ${name}\nstatus: ${status}\n---\n\nbody\n`)
}

test('parseFrontmatter reads key value lines and ignores trailing comments', () => {
  const parsed = parseFrontmatter('---\nstatus: recorded   # local checkpoint\nslice: a\ndecided_by:\n---\nbody')
  assert.deepEqual(parsed, { status: 'recorded', slice: 'a', decided_by: '' })
  assert.deepEqual(parseFrontmatter('no frontmatter'), {})
})

test('init creates a valid pending run and refuses to overwrite', () => {
  const dir = slice()
  assert.equal(validate(dir).ok, true)
  assert.deepEqual(next(dir), { state: 'run', stage: 'intake' })
  assert.throws(() => init(dir, { kind: 'react-angular', slice: 'demo' }), /already exists/)
  assert.throws(() => init(path.join(dir, 'x'), { kind: 'cobol', slice: 'x' }), /kind must be/)
})

test('a finished oracle stage continues without a gate approval', () => {
  const dir = slice()
  passUpTo(dir, 'oracle')
  assert.deepEqual(next(dir), { state: 'run', stage: 'decide' })
  assert.equal(validate(dir).ok, true)

  writeGate(dir, 'oracle', 'awaiting-approval')
  assert.equal(validate(dir).ok, true)
  assert.deepEqual(next(dir), { state: 'run', stage: 'decide' })

  writeGate(dir, 'oracle', 'recorded')
  assert.deepEqual(next(dir), { state: 'run', stage: 'decide' })
})

test('changes requested sends the run back to the stage named in the contract', () => {
  const dir = slice()
  passUpTo(dir, 'oracle')
  writeGate(dir, 'oracle', 'changes-requested')
  const result = next(dir)
  assert.equal(result.state, 'rework')
  assert.equal(result.stage, 'oracle')
  reset(dir, 'oracle')
  assert.deepEqual(next(dir), { state: 'run', stage: 'oracle' })
  assert.equal(validate(dir).ok, true)
})

test('validate allows a stage to start after a non-approved checkpoint', () => {
  const dir = slice()
  passUpTo(dir, 'oracle')
  writeGate(dir, 'oracle', 'awaiting-approval')
  edit(dir, (run) => {
    run.stages.decide = { status: 'in_progress', reason: null, updated: null }
  })
  const result = validate(dir)
  assert.equal(result.ok, true)
})

test('validate requires a reason for skipped, warned, failed and blocked stages', () => {
  const dir = slice()
  edit(dir, (run) => {
    run.stages.intake = { status: 'skipped', reason: null, updated: null }
  })

  const result = validate(dir)
  assert.equal(result.ok, false)
  assert.match(result.errors.join('\n'), /intake: status skipped needs a reason/)
})

test('validate checks source integrity state shape when present', () => {
  const dir = slice()
  edit(dir, (run) => {
    run.source_integrity.status = 'mystery'
    run.source_integrity.last_checked = 1
  })
  const result = validate(dir)
  assert.equal(result.ok, false)
  assert.match(result.errors.join('\n'), /source_integrity.status/)
  assert.match(result.errors.join('\n'), /source_integrity.last_checked/)
})

test('validate rejects a stage that follows an unfinished one and two stages in progress', () => {
  const dir = slice()
  edit(dir, (run) => {
    run.stages.intake = { status: 'in_progress', reason: null, updated: null }
    run.stages.discovery = { status: 'in_progress', reason: null, updated: null }
  })
  const errors = validate(dir).errors.join('\n')
  assert.match(errors, /more than one stage is in_progress/)
  assert.match(errors, /discovery is in_progress but intake is in_progress/)
})

test('the decisions gate is skipped when it is not required', () => {
  const dir = slice()
  passUpTo(dir, 'decide')
  writeGate(dir, 'oracle', 'recorded')
  assert.deepEqual(next(dir), { state: 'run', stage: 'plan' })
  edit(dir, (run) => {
    run.gates.decisions.required = true
  })
  assert.deepEqual(next(dir), { state: 'run', stage: 'plan' })
  writeGate(dir, 'decisions', 'awaiting-approval')
  assert.deepEqual(next(dir), { state: 'run', stage: 'plan' })
})

test('sequence plans pending stages through non-blocking checkpoints', () => {
  const dir = slice()
  assert.deepEqual(sequence(dir), {
    state: 'run',
    stages: ['intake', 'prerequisites', 'discovery', 'oracle', 'decide', 'plan', 'scaffold', 'convert', 'verify', 'quality', 'review', 'final-verify', 'report'],
    stop: { type: 'done', reason: 'sequence reaches the end of the slice' },
  })

  passUpTo(dir, 'oracle')
  writeGate(dir, 'oracle', 'recorded')
  assert.deepEqual(sequence(dir), {
    state: 'run',
    stages: ['decide', 'plan', 'scaffold', 'convert', 'verify', 'quality', 'review', 'final-verify', 'report'],
    stop: { type: 'done', reason: 'sequence reaches the end of the slice' },
  })
})

test('sequence ignores pending checkpoints but honors requested rework without mutating state', () => {
  const dir = slice()
  passUpTo(dir, 'oracle')
  writeGate(dir, 'oracle', 'awaiting-approval')
  assert.deepEqual(sequence(dir), {
    state: 'run',
    stages: ['decide', 'plan', 'scaffold', 'convert', 'verify', 'quality', 'review', 'final-verify', 'report'],
    stop: { type: 'done', reason: 'sequence reaches the end of the slice' },
  })
  assert.deepEqual(next(dir), { state: 'run', stage: 'decide' })

  writeGate(dir, 'oracle', 'changes-requested')
  assert.deepEqual(sequence(dir), {
    state: 'rework',
    stages: [],
    stop: {
      type: 'gate',
      gate: 'oracle',
      stage: 'oracle',
      reason: 'gate oracle requested changes; reset to oracle',
    },
  })
})

test('a failed stage blocks and the final checkpoint completes the slice', () => {
  const dir = slice()
  edit(dir, (run) => {
    run.stages.intake = { status: 'failed', reason: 'tool-missing', updated: null }
  })
  assert.equal(next(dir).state, 'blocked')

  const all = loadContract().stages.map((s) => s.id)
  passUpTo(dir, all[all.length - 1])
  writeGate(dir, 'oracle', 'recorded')
  writeGate(dir, 'final', 'auto-accepted')
  assert.deepEqual(next(dir), { state: 'done' })
  assert.equal(validate(dir).ok, true)
})

test('main returns exit codes: 0 run, 2 blocked, 1 on bad usage', () => {
  const dir = slice()
  const log = console.log
  console.log = () => {}
  try {
    assert.equal(main(['next', dir]), 0)
    passUpTo(dir, 'oracle')
    writeGate(dir, 'oracle', 'awaiting-approval')
    assert.equal(main(['next', dir]), 0)
    assert.equal(main(['validate', dir]), 0)
    assert.equal(main(['sequence', dir]), 0)
  } finally {
    console.log = log
  }
  const error = console.error
  console.error = () => {}
  try {
    assert.equal(main([]), 1)
    assert.equal(main(['reset', dir]), 1)
    assert.equal(main(['next', path.join(dir, 'missing')]), 1)
  } finally {
    console.error = error
  }
})
