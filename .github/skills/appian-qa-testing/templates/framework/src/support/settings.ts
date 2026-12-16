import { join } from 'node:path';

const selectedApp = process.env.QA_APP;
const selectedTarget = process.env.TARGET;
if (!selectedApp || !/^[A-Z][A-Z0-9]{1,7}$/.test(selectedApp)) {
  throw new Error('Set QA_APP to one released application code');
}
if (selectedTarget !== 'appian' && selectedTarget !== 'java') {
  throw new Error('Set TARGET to appian or java');
}

export const app = selectedApp;
export const target = selectedTarget;
export const appQa = join(__dirname, '..', '..', '..', 'apps', app, 'qa');

export function runDirectory(): string | undefined {
  const run = process.env.QA_RUN;
  if (!run) return undefined;
  if (!/^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/.test(run)) throw new Error('Invalid QA_RUN');
  return join(appQa, 'runs', run);
}
