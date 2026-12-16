import { test as base, createBdd } from 'playwright-bdd';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { AppianDriver } from '../drivers/AppianDriver';
import { TargetDriver } from '../drivers/TargetDriver';
import { Mapping, SystemDriver } from '../drivers/SystemDriver';
import { app, appQa, runDirectory, target } from './settings';

type Scenario = { id: string; actor: string; fixture: string };
type Profile = {
  systems: Record<typeof target, Omit<Mapping, 'origin'>>;
  roles: Record<string, { storageStateEnv?: Record<string, string> }>;
  fixtures: Record<string, Record<string, string>>;
};

export const test = base.extend<{ driver: SystemDriver; synthetic: Record<string, string> }>({
  storageState: async ({}, use, info) => {
    if (process.env.QA_RUN_APPROVED !== 'yes' || !runDirectory()) {
      throw new Error('An authorized non-production run ID and explicit QA_RUN_APPROVED are required');
    }
    const role = profile().roles[scenario(info.title).actor];
    if (!role) throw new Error('No approved QA role for the scenario');
    const env = role.storageStateEnv?.[target];
    if (env && !process.env[env]) throw new Error('Missing approved QA session state');
    await use(env ? process.env[env] : undefined);
  },
  driver: async ({ page }, use) => {
    const systemMapping = profile().systems[target];
    const approvedOrigin = environment()[target]?.origin;
    const configured = process.env.QA_BASE_URL;
    if (!configured || !systemMapping || !approvedOrigin) {
      throw new Error('Missing approved QA environment mapping');
    }
    const url = new URL(configured);
    if (!['http:', 'https:'].includes(url.protocol) || configured !== url.origin ||
        approvedOrigin !== url.origin) throw new Error('QA origin does not match the approved environment');
    const mapping: Mapping = { ...systemMapping, origin: url.origin };
    await page.route('**/*', route => {
      if (route.request().isNavigationRequest() && new URL(route.request().url()).origin !== url.origin) {
        return route.abort();
      }
      return route.continue();
    });
    const Driver = target === 'appian' ? AppianDriver : TargetDriver;
    await use(new Driver(page, mapping));
  },
  synthetic: async ({}, use, info) => {
    const fixture = profile().fixtures[scenario(info.title).fixture];
    if (!fixture) throw new Error('Missing approved synthetic fixture');
    await use(fixture);
  },
});

export const { Given, When, Then } = createBdd(test);

function profile(): Profile {
  return JSON.parse(readFileSync(join(__dirname, '..', '..', 'profiles', `${app}.json`), 'utf8'));
}

function environment(): Record<string, { alias?: string; origin?: string }> {
  return JSON.parse(readFileSync(join(__dirname, '..', '..', 'environments', `${app}.json`), 'utf8'));
}

function scenario(title: string): Scenario {
  const id = title.split(' ', 1)[0];
  const { scenarios } = JSON.parse(readFileSync(join(appQa, 'scenarios.json'), 'utf8'));
  const row = (scenarios as Scenario[]).find(item => item.id === id);
  if (!row) throw new Error('Cannot resolve runner scenario');
  return row;
}
