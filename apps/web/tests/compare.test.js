// Comparing wards, lines to quote, and the printed page, with sample data (PI_WEB_DATA=sample).
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const { data: sample } = JSON.parse(await readFile(new URL('../fixtures/comparison.json', import.meta.url), 'utf8'));
const { data: found } = JSON.parse(await readFile(new URL('../fixtures/search.json', import.meta.url), 'utf8'));
const rows = (page) => page.locator('[data-ward]:visible').evaluateAll((all) => all.map((row) => Number(row.dataset.ward)));

test('the reader chooses the wards, and they stay in number order', () =>
  use.on('/compare/?wards=87,12', {}, async (page) => {
    assert.deepEqual(await rows(page), [12, 87]);
    await page.locator('#add').selectOption('40');
    await page.getByRole('button', { name: 'Add', exact: true }).click();
    assert.deepEqual(await rows(page), [12, 40, 87]);
    assert.equal(new URL(page.url()).searchParams.get('wards'), '12,40,87');
    await page.getByRole('button', { name: 'Remove Ward 12' }).click();
    assert.deepEqual(await rows(page), [40, 87]);
    assert.match(await page.locator('main').innerText(), /This is not a ranking/);
  }));

test('a wrong address shows every ward, and nobody can add more than six', async () => {
  await use.on('/compare/?wards=0,999,x&kind=nothing', {}, async (page) => assert.equal((await rows(page)).length, sample.wards.length));
  await use.on('/compare/?wards=1,2,3,4,5,6,7', {}, async (page) => {
    assert.deepEqual(await rows(page), [1, 2, 3, 4, 5, 6]);
    assert.equal(await page.getByRole('button', { name: 'Add', exact: true }).isDisabled(), true);
  });
});

test('without JavaScript the table has every ward in number order, and a hidden count is never a zero', () =>
  use.on('/compare/', { javaScriptEnabled: false }, async (page) => {
    const all = await rows(page);
    assert.deepEqual(all, all.toSorted((a, b) => a - b));
    assert.equal(all.length, sample.wards.length);
    const hidden = sample.wards.filter((w) => w.reports.state === 'hidden').map((w) => Number(w.place.place_id.split(':').at(-1)));
    for (const n of hidden) assert.match(await page.locator(`[data-ward="${n}"]`).innerText(), /Hidden/);
  }));

test('the journalist view starts with lines to quote, each with period, status and source', () =>
  use.on('/water/ward-87/journalist/', {}, async (page) => {
    assert.deepEqual((await page.locator('main h2').allInnerTexts()).slice(0, 2), ['Lines to quote', 'Sources and method']);
    const lines = page.locator('.lines li');
    assert.equal(await lines.count(), found.claims.length + 1);
    for (const line of await lines.all()) {
      assert.match(await line.innerText(), /(Reported|Estimated|Known)\. Period: \w+ \d{4}.* Source: City of Cape Town, fetched on .*Public Intelligence, http/);
      assert.equal(await line.getByRole('link', { name: 'Download the figures (CSV)' }).count(), 1);
    }
  }));

test('a copied line keeps its period, status and source', () =>
  use.on('/water/ward-87/journalist/', { permissions: ['clipboard-read', 'clipboard-write'] }, async (page) => {
    const line = page.locator('.lines li').first();
    await line.getByRole('button').click();
    await line.getByText('Copied').waitFor();
    const text = await page.evaluate(() => navigator.clipboard.readText());
    assert.match(text, /^“No-water reports in Ward 87.*” Draft figures\. Do not quote\. Reported\. Period: June 2026\. Source: City of Cape Town/);
  }));

test('the printed page has its address, the date and the sources, in black and white', () =>
  use.on('/water/ward-87/?kind=network_leak', {}, async (page) => {
    await page.emulateMedia({ media: 'print' });
    await page.evaluate(() => dispatchEvent(new Event('beforeprint')));
    const line = await page.locator('.printed').innerText();
    assert.ok(line.includes('/water/ward-87/?kind=network_leak') && line.includes(String(new Date().getFullYear())), line);
    assert.equal(await page.locator('section[aria-labelledby="sources"]').isVisible(), true);
    const colours = await page.evaluate(() => {
      const style = getComputedStyle(document.documentElement);
      return ['--signal', '--contrast', '--signal-soft', '--contrast-soft', '--sea-ink'].map((name) => style.getPropertyValue(name).trim());
    });
    for (const c of colours) assert.match(c, /^#(?:([0-9a-f]{2})\1\1|([0-9a-f])\2\2)$/, c);
  }));
