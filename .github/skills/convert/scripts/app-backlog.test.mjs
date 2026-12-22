import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { backlogProblems, initApp, main, nextInApp, startSlice } from './app-backlog.mjs'
import { loadContract, main as state, next } from './conv-state.mjs'
import { refresh, update } from './logic-ledger.mjs'
import { targetDigest } from './target-digest.mjs'

function put(root, rel, text) {
  const file = path.join(root, rel)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, typeof text === 'string' ? text : JSON.stringify(text))
}

const edit = (file, change) => {
  const data = JSON.parse(fs.readFileSync(file, 'utf8'))
  change(data)
  fs.writeFileSync(file, JSON.stringify(data))
}

const router = (name) => `import { Router } from 'express'
import { fail } from '../errors.js'
export default function ${name}(db) {
  const r = Router()
  r.get('/', (req, res) => { if (!db) throw fail('No ${name} today'); res.json([]) })
  return r
}
`

const JAVA = 'services/shop-java/src/main/java/com/example/shop'

/** An application with two resources and shared code, and an empty backlog. */
function app() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'backlog-'))
  put(root, 'src/app.js', "import express from 'express'\nimport pens from './routes/pens.js'\nimport cups from './routes/cups.js'\nexport function createApp(db) {\n  const app = express()\n  app.use('/pens', pens(db))\n  app.use('/cups', cups(db))\n  return app\n}\n")
  put(root, 'src/errors.js', 'export const fail = (message) => new Error(message)\n')
  put(root, 'src/routes/pens.js', router('pens'))
  put(root, 'src/routes/cups.js', router('cups'))
  put(root, `${JAVA}/ShopApplication.java`, 'package com.example.shop;\n@SpringBootApplication\npublic class ShopApplication {}\n')
  const dir = path.join(root, '.conversion/shop')
  initApp(dir, { kind: 'node-spring', source: '.', target: 'services/shop-java' })
  return { root, dir }
}

const SLICES = [
  { id: 'shop-cups', scope: ['src/routes/cups.js'], depends_on: ['shop-base'] },
  { id: 'shop-base', scope: ['src/app.js', 'src/errors.js'], depends_on: [] },
  { id: 'shop-pens', scope: ['src/routes/pens.js'], depends_on: ['shop-base'] },
]
const plan = (dir, slices = SLICES) => edit(path.join(dir, 'app.json'), (a) => (a.slices = slices))

/** Does the work of every stage of a slice, badly enough to be short and well enough to pass. */
function finish(root, id) {
  const dir = path.join(root, '.conversion', id)
  const name = id.replace('shop-', '')
  if (name === 'base') put(root, `${JAVA}/config/WebConfiguration.java`, 'package com.example.shop.config;\npublic class WebConfiguration {}\n')
  else {
    const type = name[0].toUpperCase() + name.slice(1)
    put(root, `${JAVA}/web/${type}Controller.java`, `package com.example.shop.web;\n@RestController\n@RequestMapping("/${name}")\npublic class ${type}Controller {\n  @GetMapping\n  public String list() { return "No ${name} today"; }\n}\n`)
  }
  put(root, `.conversion/${id}/oracle/contract.json`, { exchanges: name === 'base' ? [] : [
    { id: `${name}-list`, request: { method: 'GET', path: `/${name}` }, response: { status: 200, body: [] } },
    { id: `${name}-none`, request: { method: 'GET', path: `/${name}` }, response: { status: 500, body: { error: `No ${name} today` } } },
  ] })
  put(root, `.conversion/${id}/plan.json`, { units: [{ id: 'all', source_files: name === 'base' ? ['src/app.js', 'src/errors.js'] : [`src/routes/${name}.js`] }] })
  const { ledger } = refresh(dir)
  const items = {}
  for (const i of ledger.items) if (i.type === 'function') items[i.id] = { excluded: { as: 'framework', reason: 'Spring MVC' } }
  update(dir, { items, reviewed: Object.fromEntries(ledger.items.map((i) => [i.file, 'read'])) })
  for (const stage of loadContract().stages) {
    for (const output of stage.outputs) {
      const rel = output.endsWith('/') ? `${output}notes.md` : output
      if (output !== 'target/' && !fs.existsSync(path.join(dir, rel))) put(root, `.conversion/${id}/${rel}`, output.endsWith('.json') ? '{}' : 'text')
    }
    if (stage.gate_after) put(root, `.conversion/${id}/gates/${stage.gate_after}.md`, '---\nstatus: recorded\n---\n')
  }
  edit(path.join(dir, 'run.json'), (run) => {
    for (const key of Object.keys(run.stages)) run.stages[key] = { status: 'passed', reason: null, updated: null }
  })
  replay(root, id)
}

function replay(root, id) {
  for (const folder of ['verify', 'final']) put(root, `.conversion/${id}/${folder}/diff.json`, { target_digest: targetDigest(path.join(root, 'services/shop-java')), failures: [] })
}

test('an empty or incomplete backlog names what no slice converts', () => {
  const { dir } = app()
  assert.equal(nextInApp(dir).stage, 'backlog')
  plan(dir, SLICES.filter((s) => s.id !== 'shop-pens'))
  assert.match(backlogProblems(dir).join('\n'), /src\/routes\/pens\.js is in no slice/)
  assert.match(nextInApp(dir).note, /pens\.js/)
  edit(path.join(dir, 'app.json'), (a) => (a.left_out = [{ file: 'src/routes/pens.js', reason: 'not needed' }]))
  assert.match(backlogProblems(dir).join('\n'), /pens\.js answers requests, so it cannot be left out/)
})

test('bad ids, dependencies and scopes are rejected', () => {
  const { dir } = app()
  plan(dir, [
    { id: 'shop', scope: ['src/app.js'], depends_on: [] },
    { id: 'shop-a', scope: ['src/none.js'], depends_on: ['shop-b'] },
    { id: 'shop-b', scope: ['src/errors.js'], depends_on: ['shop-a', 'shop-x'] },
  ])
  const found = backlogProblems(dir).join('\n')
  assert.match(found, /shop: a slice needs its own id/)
  assert.match(found, /shop-a: scope src\/none\.js matches no source file/)
  assert.match(found, /shop-b: depends on shop-x, which is not a slice/)
  assert.match(found, /depend on each other/)
})

test('slices run in dependency order and conv-state next follows them', () => {
  const { root, dir } = app()
  plan(dir)
  assert.deepEqual(nextInApp(dir), { state: 'run', slice: 'shop-base', stage: 'intake', note: 'create it with app-backlog.mjs start' })
  startSlice(dir, 'shop-base')
  const run = JSON.parse(fs.readFileSync(path.join(root, '.conversion/shop-base/run.json'), 'utf8'))
  assert.deepEqual(run.source.scope, ['src/app.js', 'src/errors.js'])
  assert.equal(run.source.mode, 'part')
  assert.equal(run.target.path, 'services/shop-java')
  assert.equal(run.app, 'shop')
  assert.deepEqual(next(dir), { state: 'run', slice: 'shop-base', stage: 'intake' })
  assert.throws(() => startSlice(dir, 'shop-cups'), /shop-base is not finished/)

  finish(root, 'shop-base')
  assert.equal(next(dir).slice, 'shop-cups')
})

test('a blocked slice does not stop the ones that do not need it', () => {
  const { root, dir } = app()
  plan(dir)
  startSlice(dir, 'shop-base')
  finish(root, 'shop-base')
  startSlice(dir, 'shop-cups')
  edit(path.join(root, '.conversion/shop-cups/run.json'), (run) => {
    run.stages.intake = { status: 'blocked', reason: 'missing-input', updated: null }
  })
  assert.equal(nextInApp(dir).slice, 'shop-pens')
  startSlice(dir, 'shop-pens')
  finish(root, 'shop-pens')
  assert.equal(nextInApp(dir).state, 'blocked')
  assert.match(nextInApp(dir).reason, /shop-cups: .*missing-input/)
})

test('the application is done only when every slice is proven on the final code', () => {
  const { root, dir } = app()
  plan(dir)
  for (const id of ['shop-base', 'shop-cups', 'shop-pens']) {
    startSlice(dir, id)
    finish(root, id)
  }
  // Later slices changed the shared target, so the earlier results are old.
  const again = nextInApp(dir)
  assert.equal(again.stage, 'app-verify')
  assert.match(again.note, /shop-base: .*tested older target code/)
  for (const id of ['shop-base', 'shop-cups', 'shop-pens']) replay(root, id)
  assert.equal(nextInApp(dir).stage, 'app-report', nextInApp(dir).note)
  put(root, '.conversion/shop/report.md', '# Report')
  assert.deepEqual(nextInApp(dir), { state: 'done' })

  put(root, `${JAVA}/web/PensController.java`, 'package com.example.shop.web;\n@RestController\npublic class PensController {}\n')
  replay(root, 'shop-pens')
  replay(root, 'shop-base')
  replay(root, 'shop-cups')
  assert.match(nextInApp(dir).note, /shop-pens: .*GET \/pens: no controller method maps it/)
})

test('logic that every slice calls out of scope is still missing', () => {
  const { root, dir } = app()
  plan(dir)
  for (const id of ['shop-base', 'shop-cups', 'shop-pens']) {
    startSlice(dir, id)
    finish(root, id)
  }
  for (const id of ['shop-base', 'shop-cups', 'shop-pens']) replay(root, id)
  update(path.join(root, '.conversion/shop-pens'), { items: { 'endpoint:GET /pens': { excluded: { as: 'out-of-scope', reason: 'another slice' } } } })
  assert.match(nextInApp(dir).note, /endpoint:GET \/pens is converted by no slice/)
})

test('a slice answers only for its own files, although it uses others', () => {
  const { root, dir } = app()
  plan(dir)
  startSlice(dir, 'shop-base')
  const { ledger } = refresh(path.join(root, '.conversion/shop-base'))
  assert.deepEqual([...new Set(ledger.items.map((i) => i.file))], ['src/app.js', 'src/errors.js'])
})

test('main and conv-state return 0 for run and done, 2 for blocked, 1 for bad usage', () => {
  const { root, dir } = app()
  plan(dir)
  const [log, error] = [console.log, console.error]
  console.log = console.error = () => {}
  try {
    assert.equal(main(['next', dir]), 0)
    assert.equal(state(['next', dir]), 0)
    assert.equal(state(['validate', dir]), 0)
    assert.equal(state(['sequence', dir]), 0)
    assert.equal(main(['start', dir, 'shop-base']), 0)
    edit(path.join(root, '.conversion/shop-base/run.json'), (run) => {
      run.stages.intake = { status: 'blocked', reason: 'x', updated: null }
    })
    assert.equal(state(['next', dir]), 2)
    assert.equal(main(['start', dir]), 1)
    assert.equal(main(['check', path.join(root, 'none')]), 1)
  } finally {
    ;[console.log, console.error] = [log, error]
  }
})
