// Checks every page of the built site in a real browser. Run `npm run build` first.
//
// For each page: first load under 500 KB, no request to another site, core content with JavaScript off,
// no accessibility errors, no sideways scrolling, and every control reachable by keyboard with a visible
// focus outline.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { describe, test } from 'node:test';
import { useSite } from './browser.js';
import { pagePaths } from './server.js';

const LIMIT = 500_000;
const WIDTHS = [360, 768, 1440];
const axe = await readFile(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8');
const all = await pagePaths();
/** Wards and suburbs have hundreds of pages from one template. Two of each are opened in the browser. */
const pages = Object.values(Object.groupBy(all, (path) => path.replace(/\/(ward-|suburb\/|choose\/|proof\/|ask\/[a-z-]+\/ward-|unverified\/)[^/]+/, '/$1')))
  .flatMap((same) => [...new Set([same[0], same.find((path) => path.includes('ward-87')) ?? same.at(-1)])])
  .sort();
const use = useSite();

let visits = 0;
async function open(path, options = {}, waitUntil = 'load') {
  const visit = String((visits += 1));
  const context = await use.browser.newContext({
    viewport: { width: 1440, height: 900 },
    extraHTTPHeaders: { 'x-visit': visit },
    ...options,
  });
  const page = await context.newPage();
  const problems = [];
  const requests = [];
  page.on('pageerror', (error) => problems.push(`script error: ${error.message}`));
  page.on('request', (request) => requests.push(request.url()));
  page.on('response', (response) => {
    if (response.status() >= 400 && !path.startsWith('/404')) problems.push(`${response.status()} ${response.url()}`);
  });
  await page.goto(use.site.url + path, { waitUntil });
  return { page, problems, requests, bytes: use.site.sent(visit), close: () => context.close() };
}

test('the build has pages', () => assert.ok(pages.length > 0));

describe('every page', { concurrency: 4 }, () => {
  for (const path of pages) {
    test(`${path} loads under ${LIMIT / 1000} KB, only from this site, without errors`, async () => {
      const { problems, requests, bytes, close } = await open(path, {}, 'networkidle');
      await close();
      assert.deepEqual(problems, []);
      assert.deepEqual(requests.filter((url) => !url.startsWith(use.site.url) && !url.startsWith('data:')), []);
      assert.ok(bytes > 0 && bytes < LIMIT, `first load is ${bytes} bytes`);
    });

    test(`${path} shows its content with JavaScript off`, async () => {
      const { page, close } = await open(path, { javaScriptEnabled: false });
      const heading = await page.locator('main h1').innerText();
      const text = await page.locator('main').innerText();
      const dead = await page.locator('[data-needs-script]:visible').count();
      await close();
      assert.ok(heading.trim().length > 0);
      assert.ok(text.length > heading.length + 40, 'the page has little more than a heading');
      assert.equal(dead, 0, 'a control that needs JavaScript is visible without it');
    });

    test(`${path} has no accessibility errors and fits every width`, async () => {
      const { page, close } = await open(path);
      for (const width of WIDTHS) {
        await page.setViewportSize({ width, height: 900 });
        const wide = await page.evaluate(() => document.documentElement.scrollWidth);
        assert.ok(wide <= width, `at ${width} px the page is ${wide} px wide`);
        await page.evaluate(axe);
        const found = await page.evaluate(async () => {
          const result = await globalThis.axe.run(document, {
            runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'],
          });
          return result.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
        });
        assert.deepEqual(found, [], `at ${width} px`);
      }
      await close();
    });

    test(`${path} can be used with a keyboard`, async () => {
      const { page, close } = await open(path);
      const expected = await page.evaluate(() => {
        const all = document.querySelectorAll('a[href], button, input, select, textarea, summary, [tabindex="0"]');
        const names = new Set();
        const usable = [...all].filter((el) => {
          if (el.disabled || el.tabIndex < 0 || el.type === 'hidden' || !el.checkVisibility({ visibilityProperty: true })) return false;
          // One stop per radio group; the arrow keys move inside it.
          if (el.type !== 'radio') return true;
          const first = !names.has(el.name);
          names.add(el.name);
          return first;
        });
        return usable.length;
      });
      const seen = new Set();
      for (let i = 0; i < expected; i += 1) {
        await page.keyboard.press('Tab');
        const stop = await page.evaluate(() => {
          const el = document.activeElement;
          el.dataset.stop ??= String(Math.random());
          const style = getComputedStyle(el);
          const outlined = style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) >= 2;
          return { id: el.dataset.stop, tag: el.outerHTML.slice(0, 120), outlined };
        });
        assert.ok(!stop.tag.startsWith('<body'), `focus left the page after ${i} of ${expected} controls`);
        assert.ok(stop.outlined, `no visible focus outline: ${stop.tag}`);
        seen.add(stop.id);
      }
      await close();
      assert.equal(seen.size, expected, 'every control is reached once');
    });
  }
});

test('links inside the site lead to a page and a place on it', async () => {
  const missing = new Set();
  const files = new Map();
  const get = async (path) => {
    if (!files.has(path)) files.set(path, await fetch(use.site.url + path).then((r) => (r.ok ? r.text() : null)));
    return files.get(path);
  };
  for (const path of all) {
    const html = await get(path);
    for (const [, link] of html.matchAll(/<a\b[^>]*?\shref="([^"]+)"/g)) {
      const url = new URL(link.replaceAll('&amp;', '&'), use.site.url + path);
      if (url.origin !== use.site.url || url.pathname.startsWith('/api/')) continue;
      const target = await get(url.pathname);
      const place = decodeURIComponent(url.hash.slice(1));
      if (target === null || (place && !target.includes(`id="${place}"`))) missing.add(`${path}: ${link}`);
    }
  }
  assert.deepEqual([...missing].slice(0, 20), []);
});

test('Afrikaans, isiXhosa and Tshivenḓa letters are drawn in Overpass', async () => {
  const { page, close } = await open('/components/');
  const replaced = await page.evaluate(async () => {
    const letters = [...new Set(document.querySelector('#letters').innerText.replace(/\s/g, ''))];
    await document.fonts.load('32px Overpass', letters.join(''));
    const context = Object.assign(document.createElement('canvas'), { width: 60, height: 60 }).getContext('2d', {
      willReadFrequently: true,
    });
    const draw = (letter, fallback) => {
      context.clearRect(0, 0, 60, 60);
      context.font = `32px Overpass, ${fallback}`;
      context.fillText(letter, 10, 42);
      return context.getImageData(0, 0, 60, 60).data.join();
    };
    // A letter that Overpass lacks is drawn by the fallback, so it changes when the fallback changes.
    return letters.filter((letter) => draw(letter, 'monospace') !== draw(letter, 'serif'));
  });
  await close();
  assert.deepEqual(replaced, []);
});
