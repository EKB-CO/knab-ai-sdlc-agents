import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { main, orderUnits } from './unit-order.mjs'

const unit = (id, kind, depends_on = [], file = `src/${id}.ts`) => ({ id, kind, depends_on, source_files: [file] })

test('dependencies come first and phases break ties', () => {
  const plan = {
    kind: 'react-angular',
    units: [
      unit('routes', 'routing', ['page']),
      unit('page', 'page', ['card', 'store']),
      unit('card', 'component'),
      unit('store', 'store', ['util']),
      unit('util', 'module'),
      unit('api', 'api'),
    ],
  }
  const { order, cycles } = orderUnits(plan)
  assert.deepEqual(order, ['util', 'api', 'store', 'card', 'page', 'routes'])
  assert.deepEqual(cycles, [])
})

test('backend order is entities, dtos, repositories, services, controllers, global', () => {
  const plan = {
    kind: 'node-spring',
    units: [
      unit('global', 'global'),
      unit('orders-controller', 'controller', ['orders-service']),
      unit('orders-service', 'service', ['orders-repo']),
      unit('orders-repo', 'repository', ['orders-entity']),
      unit('orders-entity', 'entity'),
      unit('orders-dto', 'dto'),
      unit('auth', 'middleware'),
    ],
  }
  assert.deepEqual(orderUnits(plan).order, [
    'orders-entity',
    'orders-dto',
    'orders-repo',
    'orders-service',
    'auth',
    'orders-controller',
    'global',
  ])
})

test('ties inside a phase follow the source path, then the id', () => {
  const plan = {
    kind: 'react-angular',
    units: [unit('b', 'component', [], 'src/z.tsx'), unit('a', 'component', [], 'src/y.tsx'), unit('c', 'component', [], 'src/y.tsx')],
  }
  assert.deepEqual(orderUnits(plan).order, ['a', 'c', 'b'])
})

test('a cycle is broken at the cheapest unit and reported', () => {
  const plan = {
    kind: 'react-angular',
    units: [unit('hook', 'hook', ['page']), unit('page', 'page', ['hook']), unit('shell', 'routing', ['page'])],
  }
  const { order, cycles } = orderUnits(plan)
  assert.deepEqual(cycles, [['hook', 'page']])
  assert.deepEqual(order, ['hook', 'page', 'shell'])
})

test('skipped units, unknown kinds and missing dependencies are reported', () => {
  const plan = {
    kind: 'react-angular',
    units: [
      { ...unit('setup', 'module'), skip: 'test support file' },
      unit('thing', 'widget', ['ghost']),
      unit('self', 'module', ['self']),
    ],
  }
  const result = orderUnits(plan)
  assert.deepEqual(result.skipped, ['setup'])
  assert.deepEqual(result.unknown_kinds, [{ unit: 'thing', kind: 'widget' }])
  assert.deepEqual(result.missing_dependencies, [{ unit: 'thing', dependency: 'ghost' }])
  assert.deepEqual(result.order, ['self', 'thing'])
})

test('invalid plans are rejected', () => {
  assert.throws(() => orderUnits({ units: 3 }), /must be a list/)
  assert.throws(() => orderUnits({ kind: 'react-angular', units: [{ kind: 'page' }] }), /needs an id/)
  assert.throws(
    () => orderUnits({ kind: 'react-angular', units: [unit('a', 'page'), unit('a', 'page')] }),
    /duplicate unit id a/,
  )
})

test('main writes the order into plan.json and --strict flags problems', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'unit-order-'))
  const file = path.join(dir, 'plan.json')
  fs.writeFileSync(file, JSON.stringify({ kind: 'react-angular', units: [unit('b', 'page', ['a']), unit('a', 'module')] }))
  const log = console.log
  console.log = () => {}
  try {
    assert.equal(main([file, '--write']), 0)
    assert.deepEqual(JSON.parse(fs.readFileSync(file, 'utf8')).order, ['a', 'b'])
    fs.writeFileSync(file, JSON.stringify({ kind: 'react-angular', units: [unit('a', 'page', ['x'])] }))
    assert.equal(main([file, '--strict']), 3)
    assert.equal(main([file]), 0)
  } finally {
    console.log = log
  }
  const error = console.error
  console.error = () => {}
  try {
    assert.equal(main([]), 1)
    assert.equal(main([path.join(dir, 'nope.json')]), 1)
  } finally {
    console.error = error
  }
})

test('a plan with resources is ordered resource by resource, shared first and dependencies before dependents', () => {
  const of = (resource, u) => ({ ...u, resource })
  const plan = {
    kind: 'node-spring',
    units: [
      of('carts', unit('carts-dto', 'dto')),
      of('carts', unit('carts-service', 'service', ['carts-dto', 'products-service'])),
      of('carts', unit('carts-controller', 'controller', ['carts-service'])),
      of('products', unit('products-dto', 'dto')),
      of('products', unit('products-service', 'service', ['products-dto', 'errors'])),
      of('products', unit('products-controller', 'controller', ['products-service'])),
      of('shared', unit('errors', 'global')),
    ],
  }
  assert.deepEqual(orderUnits(plan).order, ['errors', 'products-dto', 'products-service', 'products-controller', 'carts-dto', 'carts-service', 'carts-controller'])
})
