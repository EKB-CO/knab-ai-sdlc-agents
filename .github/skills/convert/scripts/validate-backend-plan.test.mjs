import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { main, validateBackendPlan } from './validate-backend-plan.mjs'

const unit = (id, kind, target, extra = {}) => ({
  id,
  kind,
  source_files: [`src/${id}.cs`],
  target_files: [`converted-spring/src/main/java/com/example/store/${target}`],
  mapping_rules: ['general', kind],
  depends_on: [],
  ...extra,
})

test('rejects a store-style collapsed api and services unit targeting Application.java', () => {
  const plan = {
    kind: 'dotnet-spring',
    units: [
      unit('api-and-services', 'controller service repository', 'StoreApplication.java', {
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

test('accepts a layered backend plan', () => {
  const plan = {
    kind: 'dotnet-spring',
    units: [
      unit('order-entity', 'entity', 'entity/OrderEntity.java'),
      unit('order-repository', 'repository', 'repository/OrderRepository.java', { depends_on: ['order-entity'] }),
      unit('order-request', 'dto', 'dto/OrderRequest.java'),
      unit('order-service', 'service', 'service/OrderService.java', { depends_on: ['order-repository'] }),
      unit('orders-controller', 'controller', 'web/OrdersController.java', {
        depends_on: ['order-service', 'order-request'],
      }),
      unit('mobile-facade', 'facade', 'web/MobileFacadeController.java', { mapping_rules: ['general', 'facade'] }),
      unit('appian-client', 'client', 'client/AppianClient.java', {
        target_files: ['src/main/java/com/example/store/client/AppianClient.java'],
      }),
    ],
  }
  assert.deepEqual(validateBackendPlan(plan), [])
})

test('rejects missing evidence, bad kinds and misplaced target packages', () => {
  const plan = {
    kind: 'dotnet-spring',
    units: [
      unit('orders-controller', 'controller', 'service/OrdersController.java', {
        source_files: [],
        mapping_rules: [],
      }),
      unit('scaffold', 'spring-scaffold', 'Application.java'),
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
  fs.writeFileSync(file, JSON.stringify({ kind: 'dotnet-spring', units: [unit('order-service', 'service', 'service/OrderService.java')] }))
  const log = console.log
  const error = console.error
  console.log = () => {}
  console.error = () => {}
  try {
    assert.equal(main([file]), 0)
    fs.writeFileSync(file, JSON.stringify({ kind: 'dotnet-spring', units: [unit('bad', 'service', 'StoreApplication.java')] }))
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
    units: [unit('order-entity', 'entity', 'entity/OrderEntity.java')],
    skipped: [
      { path: 'src/routes/*.js', reason: 'Other route modules are explicitly outside the categories slice' },
      { path: 'src/services/', reason: 'later' },
      { path: 'test/store.test.js' },
      { path: 'src/server.js', reason: 'entry point' },
    ],
  }
  const problems = validateBackendPlan(plan)
  assert.equal(problems.length, 3)
  assert.match(problems[0], /skipped src\/routes\/\*\.js: name one file per entry/)
  assert.match(problems[1], /skipped src\/services\/: name one file per entry/)
  assert.match(problems[2], /skipped test\/store\.test\.js: a reason is required/)
})
