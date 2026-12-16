import { Given, When, Then } from '../support/world';

function requestReference(synthetic: Record<string, string>): string {
  if (!Object.hasOwn(synthetic, 'requestReference') || typeof synthetic.requestReference !== 'string') {
    throw new Error('Missing synthetic request reference');
  }
  return synthetic.requestReference;
}

Given('I open {string}', async ({ driver }, name: string) => {
  await driver.open(name);
});

Given('the request in {string} shows {string}', async ({ driver, synthetic }, region: string, state: string) => {
  await driver.seeRequestOutcome(region, requestReference(synthetic), state);
});

When('I fill {string} with fixture value {string}', async ({ driver, synthetic }, field: string, key: string) => {
  if (!Object.hasOwn(synthetic, key)) throw new Error('Missing synthetic fixture value');
  await driver.fill(field, synthetic[key]);
});

When('I choose {string}', async ({ driver }, button: string) => {
  await driver.click(button);
});

Then('I see {string}', async ({ driver }, value: string) => {
  await driver.see(value);
});

Then('I see {string} for the request in {string}', async ({ driver, synthetic }, outcome: string, region: string) => {
  await driver.seeRequestOutcome(region, requestReference(synthetic), outcome);
});
