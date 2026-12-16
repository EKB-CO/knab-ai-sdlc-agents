import { defineConfig } from '@playwright/test';
import { defineBddConfig } from 'playwright-bdd';
import { app, appQa, runDirectory, target } from './src/support/settings';
import { join } from 'node:path';

const testDir = defineBddConfig({
  featuresRoot: join(appQa, 'features'),
  features: join(appQa, 'features', `${app}.feature`),
  steps: ['src/support/world.ts', 'src/steps/**/*.ts', `../apps/${app}/qa/steps/**/*.ts`],
  outputDir: `.features-gen/${app}`,
});
const output = runDirectory();

export default defineConfig({
  testDir,
  forbidOnly: true,
  workers: 1,
  retries: 0,
  outputDir: output ? join(output, 'test-results') : 'test-results',
  reporter: output ? [
    ['json', { outputFile: join(output, 'playwright.json') }],
    ['allure-playwright', { resultsDir: join(output, 'allure-results') }],
  ] : [['list']],
  projects: [{ name: target }],
  use: {
    trace: output && process.env.QA_CAPTURE_APPROVED === 'yes' ? 'retain-on-failure' : 'off',
    screenshot: output && process.env.QA_CAPTURE_APPROVED === 'yes' ? 'only-on-failure' : 'off',
    video: 'off',
    serviceWorkers: 'block',
  },
});
