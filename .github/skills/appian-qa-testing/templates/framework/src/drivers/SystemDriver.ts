import { expect, Page } from '@playwright/test';

export type Mapping = {
  origin: string; // from environments/<APP>.json, never from the reviewed profile
  pages: Record<string, string>;
  labels: Record<string, string>;
  api?: Record<string, string>;
};

export class SystemDriver {
  constructor(protected page: Page, protected mapping: Mapping) {}

  protected url(path: string): URL {
    const url = new URL(path, this.mapping.origin);
    if (url.origin !== this.mapping.origin || url.username || url.password) {
      throw new Error('Mapping left the authorized QA origin');
    }
    return url;
  }

  protected lookup(map: Record<string, string>, name: string): string {
    if (!Object.hasOwn(map, name) || !map[name]) throw new Error('Missing approved QA mapping');
    return map[name];
  }

  async open(name: string) {
    await this.page.goto(this.url(this.lookup(this.mapping.pages, name)).href);
    if (new URL(this.page.url()).origin !== this.mapping.origin) {
      throw new Error('Navigation left the approved QA origin');
    }
  }

  async fill(field: string, value: string) {
    await this.page.getByLabel(this.mapping.labels[field] ?? field, { exact: true }).fill(value);
  }

  async click(button: string) {
    await this.page.getByRole('button', { name: this.mapping.labels[button] ?? button, exact: true }).click();
  }

  async see(value: string) {
    await expect(this.page.getByText(value, { exact: true })).toBeVisible();
  }

  async seeRequestOutcome(region: string, reference: string, outcome: string) {
    if (!reference.trim() || !outcome.trim() || reference === outcome) {
      throw new Error('Request reference and expected outcome must be distinct, non-empty values');
    }
    const request = this.page.getByRole('region', {
      name: this.lookup(this.mapping.labels, region), exact: true,
    });
    await expect(request).toHaveCount(1);
    await expect(request.getByText(reference, { exact: true })).toBeVisible();
    await expect(request.getByText(outcome, { exact: true })).toBeVisible();
  }

  async read(name: string): Promise<unknown> {
    throw new Error(`No approved service read adapter for ${name}`);
  }
}
