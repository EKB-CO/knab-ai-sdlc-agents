import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { DOMAINS, forEachDomain, javaFolder } from './_testing-domains.mjs'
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

const [ANY] = DOMAINS
const TARGET = 'services/app-java'

const router = ({ variable, plural }) => `import { Router } from 'express'
import { fail } from '../errors.js'
export default function ${variable}(db) {
  const r = Router()
  r.get('/', (req, res) => { if (!db) throw fail('No ${plural} today'); res.json([]) })
  return r
}
`

/** An application with two resources and shared code, and an empty backlog. */
function app(d = ANY) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'backlog-'))
  const [one, two] = [d, d.other]
  put(root, 'src/app.js', `import express from 'express'
import ${one.variable} from './routes/${one.plural}.js'
import ${two.variable} from './routes/${two.plural}.js'
export function createApp(db) {
  const app = express()
  app.use('/${one.plural}', ${one.variable}(db))
  app.use('/${two.plural}', ${two.variable}(db))
  return app
}
`)
  put(root, 'src/errors.js', 'export const fail = (message) => new Error(message)\n')
  for (const resource of [one, two]) put(root, `src/routes/${resource.plural}.js`, router(resource))
  put(root, `${TARGET}/${javaFolder(d)}/${d.app}.java`, `package ${d.basePackage};\n@SpringBootApplication\npublic class ${d.app} {}\n`)
  const dir = path.join(root, '.conversion', d.name)
  initApp(dir, { kind: 'node-spring', source: '.', target: TARGET })
  return { root, dir, base: `${d.name}-base`, one: `${d.name}-${one.plural}`, two: `${d.name}-${two.plural}` }
}

/** The second resource is listed first, so that only the dependencies put the shared code in front. */
const slicesOf = (d) => [
  { id: `${d.name}-${d.other.plural}`, scope: [`src/routes/${d.other.plural}.js`], depends_on: [`${d.name}-base`] },
  { id: `${d.name}-base`, scope: ['src/app.js', 'src/errors.js'], depends_on: [] },
  { id: `${d.name}-${d.plural}`, scope: [`src/routes/${d.plural}.js`], depends_on: [`${d.name}-base`] },
]
const plan = (dir, slices) => edit(path.join(dir, 'app.json'), (a) => (a.slices = slices))

/** Does the work of every stage of a slice, badly enough to be short and well enough to pass. */
function finish(root, id, d = ANY) {
  const dir = path.join(root, '.conversion', id)
  const java = `${TARGET}/${javaFolder(d)}`
  const resource = [d, d.other].find((one) => id === `${d.name}-${one.plural}`)
  if (!resource) put(root, `${java}/config/WebConfiguration.java`, `package ${d.basePackage}.config;\npublic class WebConfiguration {}\n`)
  else {
    const { type, plural } = resource
    put(root, `${java}/web/${type}Controller.java`, `package ${d.basePackage}.web;\n@RestController\n@RequestMapping("/${plural}")\npublic class ${type}Controller {\n  @GetMapping\n  public String list() { return "No ${plural} today"; }\n}\n`)
  }
  put(root, `.conversion/${id}/oracle/contract.json`, { exchanges: !resource ? [] : [
    { id: 'list', request: { method: 'GET', path: `/${resource.plural}` }, response: { status: 200, body: [] } },
    { id: 'none', request: { method: 'GET', path: `/${resource.plural}` }, response: { status: 500, body: { error: `No ${resource.plural} today` } } },
  ] })
  put(root, `.conversion/${id}/plan.json`, { units: [{ id: 'all', source_files: resource ? [`src/routes/${resource.plural}.js`] : ['src/app.js', 'src/errors.js'] }] })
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
  for (const folder of ['verify', 'final']) put(root, `.conversion/${id}/${folder}/diff.json`, { target_digest: targetDigest(path.join(root, TARGET)), failures: [] })
}

test('an empty or incomplete backlog names what no slice converts', () => {
  const { dir, one } = app()
  const file = `src/routes/${ANY.plural}.js`
  assert.equal(nextInApp(dir).stage, 'backlog')
  plan(dir, slicesOf(ANY).filter((s) => s.id !== one))
  assert.ok(backlogProblems(dir).join('\n').includes(`${file} is in no slice`))
  assert.ok(nextInApp(dir).note.includes(file))
  edit(path.join(dir, 'app.json'), (a) => (a.left_out = [{ file, reason: 'not needed' }]))
  assert.ok(backlogProblems(dir).join('\n').includes(`${file} answers requests, so it cannot be left out`))
})

test('bad ids, dependencies and scopes are rejected', () => {
  const { dir } = app()
  plan(dir, [
    { id: ANY.name, scope: ['src/app.js'], depends_on: [] },
    { id: 'part-a', scope: ['src/none.js'], depends_on: ['part-b'] },
    { id: 'part-b', scope: ['src/errors.js'], depends_on: ['part-a', 'part-x'] },
  ])
  const found = backlogProblems(dir).join('\n')
  assert.match(found, new RegExp(`${ANY.name}: a slice needs its own id`))
  assert.match(found, /part-a: scope src\/none\.js matches no source file/)
  assert.match(found, /part-b: depends on part-x, which is not a slice/)
  assert.match(found, /depend on each other/)
})

forEachDomain('slices run in dependency order and conv-state next follows them', (d) => {
  const { root, dir, base, one, two } = app(d)
  plan(dir, slicesOf(d))
  assert.deepEqual(nextInApp(dir), { state: 'run', slice: base, stage: 'intake', note: 'create it with app-backlog.mjs start' })
  startSlice(dir, base)
  const run = JSON.parse(fs.readFileSync(path.join(root, `.conversion/${base}/run.json`), 'utf8'))
  assert.deepEqual(run.source.scope, ['src/app.js', 'src/errors.js'])
  assert.equal(run.source.mode, 'part')
  assert.equal(run.target.path, TARGET)
  assert.equal(run.app, d.name)
  assert.deepEqual(next(dir), { state: 'run', slice: base, stage: 'intake' })
  assert.throws(() => startSlice(dir, two), new RegExp(`${base} is not finished`))

  finish(root, base, d)
  assert.equal(next(dir).slice, two)
})

test('a blocked slice does not stop the ones that do not need it', () => {
  const { root, dir, base, one, two } = app()
  plan(dir, slicesOf(ANY))
  startSlice(dir, base)
  finish(root, base)
  startSlice(dir, two)
  edit(path.join(root, `.conversion/${two}/run.json`), (run) => {
    run.stages.intake = { status: 'blocked', reason: 'missing-input', updated: null }
  })
  assert.equal(nextInApp(dir).slice, one)
  startSlice(dir, one)
  finish(root, one)
  assert.equal(nextInApp(dir).state, 'blocked')
  assert.match(nextInApp(dir).reason, new RegExp(`${two}: .*missing-input`))
})

forEachDomain('the application is done only when every slice is proven on the final code', (d) => {
  const { root, dir, base, one, two } = app(d)
  plan(dir, slicesOf(d))
  for (const id of [base, two, one]) {
    startSlice(dir, id)
    finish(root, id, d)
  }
  // Later slices changed the shared target, so the earlier results are old.
  const again = nextInApp(dir)
  assert.equal(again.stage, 'app-verify')
  assert.match(again.note, new RegExp(`${base}: .*tested older target code`))
  for (const id of [base, two, one]) replay(root, id)
  assert.equal(nextInApp(dir).stage, 'app-report', nextInApp(dir).note)
  put(root, `.conversion/${d.name}/report.md`, '# Report')
  assert.deepEqual(nextInApp(dir), { state: 'done' })

  put(root, `${TARGET}/${javaFolder(d)}/web/${d.type}Controller.java`, `package ${d.basePackage}.web;\n@RestController\npublic class ${d.type}Controller {}\n`)
  replay(root, one)
  replay(root, base)
  replay(root, two)
  assert.match(nextInApp(dir).note, new RegExp(`${one}: .*GET /${d.plural}: no controller method maps it`))
})

test('logic that every slice calls out of scope is still missing', () => {
  const { root, dir, base, one, two } = app()
  plan(dir, slicesOf(ANY))
  for (const id of [base, two, one]) {
    startSlice(dir, id)
    finish(root, id)
  }
  for (const id of [base, two, one]) replay(root, id)
  update(path.join(root, `.conversion/${one}`), { items: { [`endpoint:GET /${ANY.plural}`]: { excluded: { as: 'out-of-scope', reason: 'another slice' } } } })
  assert.match(nextInApp(dir).note, new RegExp(`endpoint:GET /${ANY.plural} is converted by no slice`))
})

test('a slice answers only for its own files, although it uses others', () => {
  const { root, dir, base } = app()
  plan(dir, slicesOf(ANY))
  startSlice(dir, base)
  const { ledger } = refresh(path.join(root, `.conversion/${base}`))
  assert.deepEqual([...new Set(ledger.items.map((i) => i.file))], ['src/app.js', 'src/errors.js'])
})

test('main and conv-state return 0 for run and done, 2 for blocked, 1 for bad usage', () => {
  const { root, dir, base } = app()
  plan(dir, slicesOf(ANY))
  const [log, error] = [console.log, console.error]
  console.log = console.error = () => {}
  try {
    assert.equal(main(['next', dir]), 0)
    assert.equal(state(['next', dir]), 0)
    assert.equal(state(['validate', dir]), 0)
    assert.equal(state(['sequence', dir]), 0)
    assert.equal(main(['start', dir, base]), 0)
    edit(path.join(root, `.conversion/${base}/run.json`), (run) => {
      run.stages.intake = { status: 'blocked', reason: 'x', updated: null }
    })
    assert.equal(state(['next', dir]), 2)
    assert.equal(main(['start', dir]), 1)
    assert.equal(main(['check', path.join(root, 'none')]), 1)
  } finally {
    ;[console.log, console.error] = [log, error]
  }
})
