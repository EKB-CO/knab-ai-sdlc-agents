import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { compareContracts, findVolatile, main, openapiSubset } from './contract-diff.mjs'

const exchange = (id, status, body, content_type = 'application/json') => ({
  id,
  request: { method: 'GET', path: `/api/${id}` },
  response: { status, content_type, body },
})

test('equal exchanges pass; status, content type, field and value differences fail', () => {
  const recorded = {
    exchanges: [
      exchange('same', 200, { id: 1, name: 'Mug' }),
      exchange('status', 200, { ok: true }),
      exchange('type', 200, { ok: true }),
      exchange('fields', 200, { a: 1, b: 2 }),
      exchange('value', 200, { price: 9.5 }),
      exchange('order', 200, [1, 2, 3]),
    ],
  }
  const replayed = {
    exchanges: [
      exchange('same', 200, { name: 'Mug', id: 1 }),
      exchange('status', 404, { ok: true }),
      exchange('type', 200, { ok: true }, 'text/html'),
      exchange('fields', 200, { a: 1, c: 3 }),
      exchange('value', 200, { price: 9 }),
      exchange('order', 200, [1, 3, 2]),
    ],
  }
  const result = compareContracts(recorded, replayed)
  assert.equal(result.summary.passed, 1)
  assert.equal(result.summary.failed, 5)
  const kinds = result.differences.map((d) => `${d.id}:${d.kind}`)
  assert.ok(kinds.includes('status:status'))
  assert.ok(kinds.includes('type:content-type'))
  assert.ok(kinds.includes('fields:missing-field'))
  assert.ok(kinds.includes('fields:extra-field'))
  assert.ok(kinds.includes('value:value'))
  assert.ok(kinds.filter((k) => k.startsWith('order:')).length >= 1)
})

test('content type compares the media type only', () => {
  const result = compareContracts(
    { exchanges: [exchange('a', 200, { x: 1 }, 'application/json; charset=utf-8')] },
    { exchanges: [exchange('a', 200, { x: 1 }, 'application/json')] },
  )
  assert.equal(result.summary.failed, 0)
})

test('volatile paths compare their type only and wildcard array items', () => {
  const recorded = {
    exchanges: [exchange('create', 201, { id: 7, createdAt: 'a', items: [{ updatedAt: 'x' }, { updatedAt: 'y' }], name: 'Mug' })],
    volatile: [{ id: 'create', paths: ['$.id', '$.createdAt'] }, { paths: ['$.items[*].updatedAt'] }],
  }
  const same = compareContracts(recorded, {
    exchanges: [exchange('create', 201, { id: 99, createdAt: 'b', items: [{ updatedAt: 'p' }, { updatedAt: 'q' }], name: 'Mug' })],
  })
  assert.equal(same.summary.failed, 0)

  const wrongType = compareContracts(recorded, {
    exchanges: [exchange('create', 201, { id: '99', createdAt: 'b', items: [{ updatedAt: 'p' }, { updatedAt: 'q' }], name: 'Mug' })],
  })
  assert.equal(wrongType.differences[0].kind, 'volatile-type')

  const wrongName = compareContracts(recorded, {
    exchanges: [exchange('create', 201, { id: 1, createdAt: 'b', items: [{ updatedAt: 'p' }, { updatedAt: 'q' }], name: 'Cup' })],
  })
  assert.equal(wrongName.differences[0].path, '$.name')
})

test('an ISO instant in another notation is noted, not failed', () => {
  const result = compareContracts(
    { exchanges: [exchange('t', 200, { at: '2026-01-02T03:04:05.000Z' })] },
    { exchanges: [exchange('t', 200, { at: '2026-01-02T04:04:05+01:00' })] },
  )
  assert.equal(result.summary.failed, 0)
  assert.equal(result.summary.noted, 1)
  assert.equal(result.notes[0].path, '$.at')
})

test('missing and extra exchanges fail; text bodies compare as text; stringified JSON is parsed', () => {
  const result = compareContracts(
    { exchanges: [exchange('a', 200, 'hello', 'text/plain'), exchange('b', 200, '{"x":1}')] },
    { exchanges: [exchange('a', 200, 'hello!', 'text/plain'), exchange('c', 200, {})] },
  )
  const kinds = result.differences.map((d) => `${d.id}:${d.kind}`)
  assert.deepEqual(kinds.sort(), ['a:text', 'b:missing-exchange', 'c:extra-exchange'])
  const json = compareContracts(
    { exchanges: [exchange('b', 200, '{"x":1}')] },
    { exchanges: [exchange('b', 200, { x: 1 })] },
  )
  assert.equal(json.summary.failed, 0)
})

test('findVolatile lists changed value paths with array indexes generalised, and unstable probes', () => {
  const first = {
    exchanges: [
      exchange('create', 201, { id: 1, items: [{ at: 'a' }, { at: 'b' }], name: 'Mug' }),
      exchange('shape', 200, { a: 1 }),
      exchange('status', 200, {}),
      exchange('same', 200, { k: 1 }),
    ],
  }
  const second = {
    exchanges: [
      exchange('create', 201, { id: 2, items: [{ at: 'c' }, { at: 'd' }], name: 'Mug' }),
      exchange('shape', 200, { a: 1, extra: true }),
      exchange('status', 500, {}),
      exchange('same', 200, { k: 1 }),
    ],
  }
  const { volatile, unstable } = findVolatile(first, second)
  assert.deepEqual(volatile, [{ id: 'create', paths: ['$.id', '$.items[*].at'] }])
  assert.deepEqual(unstable.sort(), ['shape', 'status'])
})

test('openapiSubset reports calls outside the document and honours server base paths', () => {
  const openapi = {
    servers: [{ url: 'http://localhost:8080/api' }],
    paths: { '/items': { get: {}, post: {} }, '/items/{id}': { get: {} } },
  }
  const logs = [
    { name: 'a.json', document: { calls: [{ method: 'GET', path: '/api/items/42' }, { method: 'DELETE', path: '/api/items/42' }] } },
    { name: 'b.json', document: [{ method: 'GET', path: '/items?limit=3' }, { method: 'GET', path: '/other' }] },
  ]
  const result = openapiSubset(openapi, logs)
  assert.equal(result.checked, 4)
  assert.deepEqual(
    result.violations.map((v) => `${v.method} ${v.path}`),
    ['DELETE /api/items/42', 'GET /other'],
  )
})

test('main compares files, writes --out and returns the exit code', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'contract-diff-'))
  const recorded = path.join(dir, 'recorded.json')
  const replayed = path.join(dir, 'replayed.json')
  const out = path.join(dir, 'diff.json')
  fs.writeFileSync(recorded, JSON.stringify({ exchanges: [exchange('a', 200, { x: 1 })] }))
  fs.writeFileSync(replayed, JSON.stringify({ exchanges: [exchange('a', 200, { x: 2 })] }))
  const log = console.log
  console.log = () => {}
  try {
    assert.equal(main(['compare', recorded, replayed, '--out', out]), 1)
    assert.equal(JSON.parse(fs.readFileSync(out, 'utf8')).summary.failed, 1)
    fs.writeFileSync(replayed, JSON.stringify({ exchanges: [exchange('a', 200, { x: 1 })] }))
    assert.equal(main(['compare', recorded, replayed]), 0)
    const volatileFile = path.join(dir, 'volatile.json')
    assert.equal(main(['volatile', recorded, replayed, '--out', volatileFile]), 0)
    assert.deepEqual(JSON.parse(fs.readFileSync(volatileFile, 'utf8')), { volatile: [], unstable: [] })
  } finally {
    console.log = log
  }
  const error = console.error
  console.error = () => {}
  try {
    assert.equal(main([]), 1)
    assert.equal(main(['compare', recorded]), 1)
    assert.equal(main(['compare', recorded, path.join(dir, 'missing.json')]), 1)
  } finally {
    console.error = error
  }
})

test('recorded headers are compared: missing and changed fail, extra is noted, transport is ignored', () => {
  const withHeaders = (id, headers) => ({ id, request: {}, response: { status: 200, content_type: 'application/json', headers, body: {} } })
  const recorded = {
    exchanges: [
      withHeaders('changed', { Location: '/items/1', Date: 'a' }),
      withHeaders('missing', { 'X-Total': '3' }),
      withHeaders('same', { 'x-request-id': 'a', 'set-cookie': 'sid=${REDACTED}; HttpOnly' }),
      withHeaders('cookie', { 'set-cookie': 'sid=abc; HttpOnly' }),
      { id: 'none', request: {}, response: { status: 200, content_type: 'application/json', body: {} } },
    ],
    volatile: [{ headers: ['X-Request-Id'] }],
  }
  const replayed = {
    target_digest: 'abc',
    exchanges: [
      withHeaders('changed', { location: '/items/2', date: 'b' }),
      withHeaders('missing', {}),
      withHeaders('same', { 'X-Request-Id': 'b', 'Set-Cookie': 'sid=other; HttpOnly', 'X-Frame-Options': 'DENY' }),
      withHeaders('cookie', { 'set-cookie': 'sid=xyz' }),
      withHeaders('none', { location: '/x' }),
    ],
  }
  const result = compareContracts(recorded, replayed)
  assert.deepEqual(result.differences.map((d) => `${d.id}:${d.kind}:${d.path}`), [
    'changed:header:location', 'missing:missing-header:x-total', 'cookie:header:set-cookie',
  ])
  assert.ok(!JSON.stringify(result).includes('abc;'), 'cookie values are not written')
  assert.deepEqual(result.notes.map((n) => `${n.id}:${n.path}`), ['same:x-frame-options'])
  assert.equal(result.target_digest, 'abc')
  const again = { exchanges: [withHeaders('changed', { Location: '/items/9', Date: 'c' })] }
  assert.deepEqual(findVolatile({ exchanges: [recorded.exchanges[0]] }, again).volatile, [{ id: 'changed', paths: [], headers: ['location'] }])
})
