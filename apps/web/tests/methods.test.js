// Method, source, corrections, coverage and about pages. All of them are read with JavaScript off.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const off = { javaScriptEnabled: false };
const plain = (text) => text.replace(/\s+/g, ' ').trim();
const read = async (path) => readFile(new URL(path, import.meta.url), 'utf8');
const sample = async (name) => JSON.parse(await read(`../fixtures/${name}.json`)).data;

test('the method page has every heading and paragraph of methods.md, and no broken links', async () => {
  const source = await read('../../../domains/infrastructure/methods.md');
  await use.on('/methods/infrastructure/', off, async (page) => {
    assert.equal(plain(await page.locator('h1').innerText()), source.match(/^# (.+)$/m)[1]);
    const headings = [...source.matchAll(/^## (.+)$/gm)].map((m) => m[1]);
    assert.equal(await page.locator('.written h2').count(), headings.length);
    assert.equal(await page.locator('nav[aria-labelledby="contents"] a').count(), headings.length);
    const text = plain(await page.locator('.written').innerText()).replace(/[“”]/g, '"').replace(/’/g, "'");
    const paragraphs = source.split(/\n\n+/).filter((p) => /^[A-Z]/.test(p));
    for (const p of paragraphs) {
      const words = plain(p.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replaceAll('**', ''));
      assert.ok(text.includes(words), words);
    }
    const links = await page.locator('.written a').evaluateAll((all) => all.map((a) => a.getAttribute('href')));
    for (const link of links) assert.match(link, /^(https:\/\/|#|\/sources\/)/);
    assert.ok(links.some((link) => link.endsWith('/blob/main/domains/infrastructure/question.yaml')));
    assert.match(await page.locator('main').innerText(), /No expert has reviewed it yet/);
  });
});

test('a source page shows the registry entry and what the method says about its bias', async () => {
  const [first] = (await sample('sources')).sources;
  await use.on('/sources/cct-service-requests/', off, async (page) => {
    const main = plain(await page.locator('main').innerText());
    for (const text of [first.title, first.publisher, first.licence, 'SampleField', '5 October 2026']) assert.ok(main.includes(text), text);
    assert.match(main, /It shows who reports, not where all the faults are/);
    await page.locator('.box a[href^="/methods/"]').click();
    assert.equal(new URL(page.url()).hash, '#source-bias-cct_service_requests');
  });
  await use.on('/sources/cct-official-suburbs/', off, async (page) => {
    assert.match(await page.locator('main').innerText(), /We still need written permission/);
  });
});

test('the corrections log shows what changed, when and why', async () => {
  const [one] = (await sample('corrections')).corrections;
  await use.on('/corrections/', off, async (page) => {
    const row = plain(await page.locator('tbody tr').first().innerText());
    for (const text of ['5 October 2026', one.was, one.now, one.reason]) assert.ok(row.includes(text), text);
    await page.locator('tbody a').first().click();
    assert.equal(new URL(page.url()).pathname, `/proof/${one.claim_id}/`);
  });
});

test('the coverage page says what is covered, what is not, and why', () =>
  use.on('/coverage/', off, async (page) => {
    const rows = (await page.locator('tbody tr').allInnerTexts()).map(plain);
    assert.match(rows[0], /^Water and sanitation .*Covered in 118 of 118 wards/);
    assert.match(rows[1], /^Municipal spending .*Not covered yet Missing: no published ward-level indicator 3$/);
    assert.equal(await page.locator('main form[method="post"]').count(), 1);
  }));

test('a figure leads to its method and its source', () =>
  use.on('/water/ward-87/', off, async (page) => {
    assert.ok((await page.locator('main a[href="/methods/infrastructure/"]').count()) > 0);
    await page.locator('main a[href="/sources/cct-service-requests/"]').first().click();
    assert.equal((await page.locator('h1').count()), 1);
  }));
