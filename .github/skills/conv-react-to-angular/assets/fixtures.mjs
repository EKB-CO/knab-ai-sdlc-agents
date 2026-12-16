// Playwright fixture for the oracle suite. Import { test, expect } from './fixtures.mjs'.
// It logs every API call and console error of a test to $ORACLE_LOG_DIR/<test>.json. Those logs are
// the network contract that the converted app must reproduce. Environment:
//   E2E_BASE_URL         the app under test
//   ORACLE_API_PREFIX    comma separated path prefixes that are API calls (default /api)
//   ORACLE_LOG_DIR       where the per-test JSON logs go
import fs from 'node:fs'
import path from 'node:path'

import { expect, test as base } from '@playwright/test'

const prefixes = (process.env.ORACLE_API_PREFIX ?? '/api')
  .split(',')
  .map((p) => p.trim())
  .filter(Boolean)
const underPrefix = (pathname) => prefixes.some((p) => pathname.startsWith(p))

// A test can end while a request it caused is still running. Wait until no API request is in flight for
// `quiet` ms (or `timeout` ms pass), so both apps are recorded after their requests settled.
async function settled(pending, { timeout = 3000, quiet = 200, poll = 25 } = {}) {
  const deadline = Date.now() + timeout
  let idleSince = null
  while (Date.now() < deadline) {
    if (pending.size > 0) idleSince = null
    else if ((idleSince ??= Date.now()) + quiet <= Date.now()) return true
    await new Promise((resolve) => setTimeout(resolve, poll))
  }
  return pending.size === 0
}

export const test = base.extend({
  page: async ({ page }, use, testInfo) => {
    const calls = []
    const errors = []
    const requests = new Map()
    const pending = new Set()
    page.on('request', (r) => {
      const u = new URL(r.url())
      if (underPrefix(u.pathname) && r.resourceType() !== 'document') {
        const call = { method: r.method(), path: u.pathname, query: u.search, body: r.postData() ?? null, status: null }
        calls.push(call)
        requests.set(r, call)
        pending.add(r)
      }
    })
    page.on('requestfinished', (r) => pending.delete(r))
    page.on('requestfailed', (r) => pending.delete(r))
    page.on('response', (response) => {
      const call = requests.get(response.request())
      if (call) call.status = response.status()
    })
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text())
    })
    page.on('pageerror', (e) => errors.push(String(e)))

    await use(page)
    await settled(pending)

    const dir = process.env.ORACLE_LOG_DIR
    if (dir) {
      fs.mkdirSync(dir, { recursive: true })
      const id = testInfo.titlePath.join(' > ')
      const name = id.replace(/[^\w.-]+/g, '_').slice(0, 180) + '.json'
      fs.writeFileSync(path.join(dir, name), JSON.stringify({ test: id, calls, errors, status: testInfo.status }))
    }
  },
})

export { expect }
