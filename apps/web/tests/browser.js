// One browser and one server for a test file.
import { after, before } from 'node:test';
import { chromium } from 'playwright-core';
import { serve } from './server.js';

export function useSite() {
  const use = {};
  before(async () => {
    use.site = await serve();
    use.browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' });
  });
  after(async () => {
    await use.browser?.close();
    use.site?.close();
  });
  /** Opens a page, runs the check, and closes the page. */
  use.on = async (path, options, check) => {
    const context = await use.browser.newContext({ viewport: { width: 1440, height: 900 }, ...options });
    try {
      const page = await context.newPage();
      page.setDefaultTimeout(8000); // a missing part should fail soon
      await page.goto(use.site.url + path, { waitUntil: 'load' });
      return await check(page);
    } finally {
      await context.close();
    }
  };
  return use;
}
