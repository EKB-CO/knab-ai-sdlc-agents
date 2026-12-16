import { SystemDriver } from './SystemDriver';

export class TargetDriver extends SystemDriver {
  override async read(name: string): Promise<unknown> {
    const url = this.url(this.lookup(this.mapping.api ?? {}, name));
    const response = await this.page.request.get(url.href, { maxRedirects: 0 });
    if (!response.ok()) throw new Error(`Approved QA endpoint returned ${response.status()}`);
    return response.json();
  }
}
