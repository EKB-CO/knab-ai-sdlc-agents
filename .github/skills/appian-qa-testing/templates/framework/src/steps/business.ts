import { Given, When, Then } from '../support/world';

Given('I open {string}', async ({ driver }, name: string) => {
  await driver.open(name);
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
