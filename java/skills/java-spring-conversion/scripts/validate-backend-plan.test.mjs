import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { DOMAINS, forEachDomain, javaFolder } from '../../convert/scripts/_testing-domains.mjs'
import { main, validateBackendPlan } from './validate-backend-plan.mjs'

const [ANY] = DOMAINS

const unit = (d, id, kind, target, extra = {}) => ({
  id,
  kind,
  source_files: [`src/${id}.cs`],
  target_files: [`converted-spring/${javaFolder(d)}/${target}`],
  mapping_rules: ['general', kind],
  depends_on: [],
  ...extra,
})

forEachDomain('rejects a collapsed api and services unit targeting Application.java', (d) => {
  const plan = {
    kind: 'dotnet-spring',
    units: [
      unit(d, 'api-and-services', 'controller service repository', `${d.app}.java`, {
        source_files: ['Program.cs'],
        mapping_rules: ['general'],
      }),
    ],
  }
  const problems = validateBackendPlan(plan).join('\n')
  assert.match(problems, /combines multiple concerns/)
  assert.match(problems, /collapsed all-in-one/)
  assert.match(problems, /must not target Application\.java/)
})

forEachDomain('accepts a layered backend plan', (d) => {
  const id = d.plural
  const plan = {
    kind: 'dotnet-spring',
    units: [
      unit(d, `${id}-entity`, 'entity', `entity/${d.type}.java`),
      unit(d, `${id}-repository`, 'repository', `repository/${d.type}Repository.java`, { depends_on: [`${id}-entity`] }),
      unit(d, `${id}-request`, 'dto', `dto/${d.type}Request.java`),
      unit(d, `${id}-service`, 'service', `service/${d.type}Service.java`, { depends_on: [`${id}-repository`] }),
      unit(d, `${id}-controller`, 'controller', `web/${d.type}Controller.java`, {
        depends_on: [`${id}-service`, `${id}-request`],
      }),
      unit(d, 'mobile-facade', 'facade', 'web/MobileFacadeController.java', { mapping_rules: ['general', 'facade'] }),
      unit(d, 'appian-client', 'client', 'client/AppianClient.java', {
        target_files: [`${javaFolder(d)}/client/AppianClient.java`],
      }),
    ],
  }
  assert.deepEqual(validateBackendPlan(plan), [])
})

test('a business type may end in Application, the bootstrap class may not be a target', () => {
  const d = DOMAINS.find((one) => one.type.endsWith('Application'))
  const problems = (...args) => validateBackendPlan({ kind: 'node-spring', units: [unit(d, ...args)] }).join('\n')
  assert.equal(problems('repository-model', 'entity', `entity/${d.type}.java`), '')
  assert.match(problems('model', 'entity', `${d.app}.java`), /must not target Application\.java/)
  assert.match(problems('service-model', 'service', `${d.app}.java`), /collapsed all-in-one/)
})

forEachDomain('rejects missing evidence, bad kinds and misplaced target packages', (d) => {
  const plan = {
    kind: 'dotnet-spring',
    units: [
      unit(d, `${d.plural}-controller`, 'controller', `service/${d.type}Controller.java`, {
        source_files: [],
        mapping_rules: [],
      }),
      unit(d, 'scaffold', 'spring-scaffold', 'Application.java'),
    ],
  }
  const problems = validateBackendPlan(plan).join('\n')
  assert.match(problems, /source_files/)
  assert.match(problems, /mapping_rules/)
  assert.match(problems, /outside the expected package/)
  assert.match(problems, /spring-scaffold/)
})

test('main returns 3 for validation failures and 0 for valid plans', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'backend-plan-'))
  const file = path.join(dir, 'plan.json')
  fs.writeFileSync(file, JSON.stringify({ kind: 'dotnet-spring', units: [unit(ANY, 'good', 'service', `service/${ANY.type}Service.java`)] }))
  const log = console.log
  const error = console.error
  console.log = () => {}
  console.error = () => {}
  try {
    assert.equal(main([file]), 0)
    fs.writeFileSync(file, JSON.stringify({ kind: 'dotnet-spring', units: [unit(ANY, 'bad', 'service', `${ANY.app}.java`)] }))
    assert.equal(main([file]), 3)
    assert.equal(main([]), 1)
    assert.equal(main([path.join(dir, 'missing.json')]), 1)
  } finally {
    console.log = log
    console.error = error
  }
})

test('rejects a skipped entry that hides many files or has no reason', () => {
  const plan = {
    kind: 'node-spring',
    units: [unit(ANY, 'entity', 'entity', `entity/${ANY.type}.java`)],
    skipped: [
      { path: 'src/routes/*.js', reason: 'Other route modules are explicitly outside this slice' },
      { path: 'src/services/', reason: 'later' },
      { path: 'test/app.test.js' },
      { path: 'src/server.js', reason: 'entry point' },
    ],
  }
  const problems = validateBackendPlan(plan)
  assert.equal(problems.length, 3)
  assert.match(problems[0], /skipped src\/routes\/\*\.js: name one file per entry/)
  assert.match(problems[1], /skipped src\/services\/: name one file per entry/)
  assert.match(problems[2], /skipped test\/app\.test\.js: a reason is required/)
})
