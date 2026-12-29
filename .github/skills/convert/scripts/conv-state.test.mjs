import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'
import { fileURLToPath, pathToFileURL } from 'node:url'

import { close, init, loadContract, main, next, parseFrontmatter, reset, sequence, validate } from './conv-state.mjs'
import { refresh, update } from './logic-ledger.mjs'
import { targetDigest } from './target-digest.mjs'

function slice() {
  const dir = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'conv-state-')), '.conversion', 'demo')
  init(dir, { kind: 'react-angular', slice: 'demo' })
  edit(dir, (run) => {
    run.target.path = 'apps/demo'
  })
  return dir
}

function edit(dir, change) {
  const file = path.join(dir, 'run.json')
  const run = JSON.parse(fs.readFileSync(file, 'utf8'))
  change(run)
  fs.writeFileSync(file, JSON.stringify(run, null, 2))
}

function put(file, text) {
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, text)
}

const target = (dir) => path.resolve(dir, '../../apps/demo')
const result = (dir, folder, data) => put(path.join(dir, folder, 'diff.json'), JSON.stringify({ target_digest: targetDigest(target(dir)), failures: [], ...data }))

/** Marks the stages up to stageId passed and writes the evidence each of them owes. */
function passUpTo(dir, stageId) {
  const ids = loadContract().stages.map((s) => s.id)
  put(path.join(target(dir), 'src/main.ts'), 'export {}')
  for (const stage of loadContract().stages) {
    for (const output of stage.outputs) {
      if (output === 'target/' || output === 'run.json') continue
      const file = path.join(dir, output.endsWith('/') ? `${output}notes.md` : output)
      if (!fs.existsSync(file)) put(file, output.endsWith('.json') ? '{}' : 'text')
    }
    if (stage.replay_evidence) result(dir, stage.replay_evidence)
    if (stage.gate_after && !stage.gate_optional && !fs.existsSync(path.join(dir, 'gates', `${stage.gate_after}.md`))) {
      writeGate(dir, stage.gate_after, 'recorded')
    }
    if (stage.id === stageId) break
  }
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
  assert.match(next(dir).reason, /checkpoint gates\/decisions\.md is missing/)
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

test('a stage without its outputs or checkpoint is not done', () => {
  const dir = slice()
  passUpTo(dir, 'oracle')
  assert.equal(validate(dir).ok, true)

  fs.rmSync(path.join(dir, 'oracle'), { recursive: true })
  fs.rmSync(path.join(dir, 'gates/oracle.md'))
  const errors = validate(dir).errors.join('\n')
  assert.match(errors, /stage oracle: output oracle\/ is missing or empty/)
  assert.match(errors, /stage oracle: checkpoint gates\/oracle\.md is missing/)
  assert.equal(next(dir).state, 'blocked')
  assert.equal(sequence(dir).stop.type, 'evidence')
})

test('stages that prove the conversion cannot be skipped', () => {
  const dir = slice()
  passUpTo(dir, 'final-verify')
  edit(dir, (run) => {
    run.stages['final-verify'] = { status: 'skipped', reason: 'no time', updated: null }
    run.stages.review = { status: 'skipped', reason: 'not-applicable', updated: null }
  })
  const { errors } = validate(dir)
  assert.deepEqual(errors, ['stage final-verify: this stage cannot be skipped'])
})

test('replay evidence must belong to the current target code', () => {
  const dir = slice()
  passUpTo(dir, 'final-verify')
  assert.equal(validate(dir).ok, true)
  put(path.join(target(dir), 'src/main.ts'), 'export const changed = 1')
  assert.match(validate(dir).errors.join('\n'), /final\/diff\.json tested older target code/)

  result(dir, 'final', { target_digest: undefined })
  assert.match(validate(dir).errors.join('\n'), /has no target_digest/)
  fs.rmSync(path.join(dir, 'final/diff.json'))
  assert.match(validate(dir).errors.join('\n'), /final\/ has no result file/)
})

test('verify evidence may be older once later stages have changed the code', () => {
  const dir = slice()
  passUpTo(dir, 'verify')
  put(path.join(target(dir), 'src/main.ts'), 'export const quality = 1')
  assert.equal(validate(dir).ok, false)
  edit(dir, (run) => {
    run.stages.quality = { status: 'in_progress', reason: null, updated: null }
  })
  assert.equal(validate(dir).ok, true)
})

test('remaining differences must be explained in decisions.md', () => {
  const dir = slice()
  passUpTo(dir, 'final-verify')
  result(dir, 'final', { failures: [{ id: 'items-list' }, { id: 'items-create' }] })
  put(path.join(dir, 'decisions.md'), '## Other\n\n- `items-list`: wrong section\n\n## Accepted differences\n\n- `items-create`: Spring sends the charset\n- `items-list`:\n')
  assert.match(validate(dir).errors.join('\n'), /explanation in decisions\.md: items-list$/)
  fs.appendFileSync(path.join(dir, 'decisions.md'), '- `items-list`: needs_human, unit u-items\n')
  assert.equal(validate(dir).ok, true)
})

test('close writes the status only when the evidence is there', () => {
  const dir = slice()
  assert.equal(close(dir, 'intake', { status: 'passed' }).ok, false)
  assert.equal(next(dir).stage, 'intake')
  put(path.join(dir, 'intake.md'), 'scope')
  assert.equal(close(dir, 'intake', { status: 'passed' }).ok, true)
  assert.deepEqual(next(dir), { state: 'run', stage: 'prerequisites' })
  assert.equal(close(dir, 'prerequisites', { status: 'blocked' }).ok, false)
  assert.equal(close(dir, 'prerequisites', { status: 'blocked', reason: 'missing-input' }).ok, true)
  assert.throws(() => close(dir, 'intake', { status: 'pending' }), /--status must be/)
})

const JAVA = 'src/main/java/com/example/demo'

/** A Spring slice whose target has the given controller body. */
function springSlice(controllerBody = '') {
  const dir = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'conv-spring-')), '.conversion', 'demo')
  init(dir, { kind: 'node-spring', slice: 'demo' })
  edit(dir, (run) => {
    run.target.path = 'apps/demo'
  })
  put(path.join(target(dir), JAVA, 'DemoApplication.java'), 'package com.example.demo;\n@SpringBootApplication\npublic class DemoApplication {}\n')
  put(path.join(target(dir), JAVA, 'web/ItemController.java'), `package com.example.demo.web;\n@RestController\npublic class ItemController {\n${controllerBody}\n}\n`)
  return dir
}

test('convert and final-verify of a Spring slice need code that passes the structure check', () => {
  const bad = '  public void create(HttpServletRequest request) {}'
  const dir = springSlice(bad)
  passUpTo(dir, 'convert')
  assert.match(validate(dir).errors.join('\n'), /stage convert: .*ItemController\.java: .*HttpServletRequest/)
  // Later stages may be repairing the code, so only the end result is checked again.
  edit(dir, (run) => {
    run.stages.verify = { status: 'in_progress', reason: null, updated: null }
  })
  assert.doesNotMatch(validate(dir).errors.join('\n'), /HttpServletRequest/)

  const done = springSlice(bad)
  passUpTo(done, 'report')
  assert.match(validate(done).errors.join('\n'), /stage final-verify: .*HttpServletRequest/)

  const good = springSlice()
  passUpTo(good, 'convert')
  assert.doesNotMatch(validate(good).errors.join('\n'), /ItemController/)
})

test('without the java-spring-conversion skill Spring slices fail the structure check and Angular slices still work', async () => {
  const skills = fs.mkdtempSync(path.join(os.tmpdir(), 'conv-alone-'))
  fs.cpSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), path.join(skills, 'convert'), { recursive: true })
  const alone = await import(pathToFileURL(path.join(skills, 'convert', 'scripts', 'conv-state.mjs')).href)

  const spring = springSlice()
  passUpTo(spring, 'convert')
  assert.match(alone.validate(spring).errors.join('\n'), /stage convert: .*install the java-spring-conversion skill/)
  assert.doesNotMatch(validate(spring).errors.join('\n'), /java-spring-conversion/)

  const angular = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'conv-angular-')), '.conversion', 'demo')
  alone.init(angular, { kind: 'react-angular', slice: 'demo' })
  edit(angular, (run) => {
    run.target.path = 'apps/demo'
  })
  put(path.join(target(angular), 'src/main.ts'), 'export {}\n')
  passUpTo(angular, 'convert')
  assert.deepEqual(alone.validate(angular), validate(angular))
  assert.doesNotMatch(alone.validate(angular).errors.join('\n'), /java-spring-conversion/)
})

test('the logic ledger gates the stages of a backend slice', () => {
  const dir = springSlice()
  const root = path.resolve(dir, '../..')
  put(path.join(root, 'src/app.js'), "const app = express()\napp.get('/items', list)\nfunction list(req, res) { res.json([]) }\n")
  edit(dir, (run) => {
    run.source = { repo_root: '.', path: '', mode: 'app', scope: [] }
  })
  passUpTo(dir, 'discovery')
  assert.match(validate(dir).errors.join('\n'), /stage discovery: ledger\.json is missing/)
  refresh(dir)
  assert.match(validate(dir).errors.join('\n'), /stage discovery: src\/app\.js has not been read/)
  update(dir, { reviewed: { 'src/app.js': 'no rules' } })
  assert.equal(validate(dir).ok, true)

  passUpTo(dir, 'convert')
  const errors = validate(dir).errors.join('\n')
  assert.match(errors, /stage convert: endpoint:GET \/items: no controller method maps it/)
  assert.match(errors, /stage convert: function:src\/app\.js#list: no target/)
  assert.equal(next(dir).state, 'blocked')
})

test('a backend slice says whether it is the whole application or a part', () => {
  const dir = springSlice()
  passUpTo(dir, 'intake')
  assert.match(validate(dir).errors.join('\n'), /stage intake: source\.mode must be app or part/)
  edit(dir, (run) => {
    run.source.mode = 'part'
  })
  assert.match(validate(dir).errors.join('\n'), /stage intake: source\.scope is empty/)
  edit(dir, (run) => {
    run.source.scope = ['src/items.js']
  })
  assert.equal(validate(dir).ok, true)
})

test('the contract of a .NET slice says where each exchange comes from, and a derived one is never passed', () => {
  const dir = springSlice()
  edit(dir, (run) => {
    run.kind = 'dotnet-spring'
  })
  const problems = (status, exchanges) => {
    if (exchanges) put(path.join(dir, 'oracle/contract.json'), JSON.stringify({ exchanges }))
    edit(dir, (run) => {
      run.stages.oracle = { status, reason: status === 'warned' ? 'derived-contract' : null, updated: null }
    })
    return validate(dir).errors.filter((e) => /contract\.json/.test(e)).join('\n')
  }
  passUpTo(dir, 'oracle')
  const har = { id: 'a', evidence: { from: 'har' } }
  const code = { id: 'b', evidence: { from: 'code', refs: ['Controllers/ItemsController.cs:42'] } }

  assert.match(problems('passed'), /contract\.json is missing/)
  assert.match(problems('warned', []), /has no exchanges/)
  assert.equal(problems('passed', [har, { id: 'c', evidence: { from: 'live' } }]), '')
  assert.match(problems('passed', [har, code]), /1 of 2 exchanges .*derived from code.*warned/)
  assert.equal(problems('warned', [har, code]), '')
  assert.match(problems('warned', [{ id: 'd' }]), /d: evidence\.from must be har, live or code/)
  assert.match(problems('warned', [{ id: 'e', evidence: { from: 'code', refs: [] } }]), /e: evidence\.refs/)

  edit(dir, (run) => {
    run.kind = 'node-spring'
  })
  assert.equal(problems('passed', [{ id: 'd' }]), '')
})
