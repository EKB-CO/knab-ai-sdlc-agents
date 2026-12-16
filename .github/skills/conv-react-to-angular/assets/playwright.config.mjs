// Playwright config for the oracle suite. One project per viewport (profile quality.viewports).
// Sequential on purpose: the original keeps state in memory and in one scratch database.
import { defineConfig } from '@playwright/test'

const viewports = [1440, 768, 375]

export default defineConfig({
  testDir: '.',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list'], ['json', { outputFile: process.env.ORACLE_RESULT_FILE ?? 'results.json' }]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:4200',
    trace: 'off',
  },
  expect: {
    // Share of differing pixels per screenshot: pass up to 1 % (profile gates.visual.tolerance).
    toHaveScreenshot: { maxDiffPixelRatio: 0.01 },
  },
  // Flows and route checks run once on the widest viewport; screenshots run on every viewport.
  projects: viewports.map((width, index) => ({
    name: `w${width}`,
    testMatch: index === 0 ? /.*\.spec\.(ts|mjs)$/ : /visual\.spec\.(ts|mjs)$/,
    use: { viewport: { width, height: Math.round(width * 0.625) } },
  })),
})
