// The result page: the same facts in every reading view, and the choices in the page address.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { describe, test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const WARD = '/water/ward-87/';
const VIEWS = [WARD, `${WARD}journalist/`, `${WARD}councillor/`, `${WARD}researcher/`];
const { data: sample } = JSON.parse(await readFile(new URL('../fixtures/search.json', import.meta.url), 'utf8'));

/** Everything that a reading view must not change. Closed details count: the text is on the page. */
const facts = (page) =>
  page.evaluate(() => {
    const texts = (css) => [...document.querySelectorAll(css)].map((el) => el.textContent.trim()).sort();
    return {
      headline: texts('h1'),
      claims: [...document.querySelectorAll('[data-claim]')].map((el) => [el.dataset.claim, el.dataset.values, el.textContent]).sort(),
      statuses: texts('.status'),
      limitations: texts('section[aria-labelledby="care"] li'),
      sections: texts('main h2'),
      sources: texts('section[aria-labelledby="sources"] li'),
      cells: texts('main td'),
    };
  });

describe('reading views', () => {
  test('every view has the same claims, values, limitations and sources', async () => {
    const [first, ...others] = await Promise.all(VIEWS.map((path) => use.on(path, {}, facts)));
    assert.deepEqual(first.claims.map(([id]) => Number(id)), sample.claims.map((c) => c.claim_id));
    assert.deepEqual(JSON.parse(first.claims[0][1]), sample.claims[0].values);
    assert.deepEqual(first.limitations, sample.limitations.toSorted());
    assert.ok(first.cells.length > 0);
    for (const other of others) assert.deepEqual(other, first);
  });

  test('views differ in order, and the caveats are visible in all of them', async () => {
    const orders = await Promise.all(
      VIEWS.map((path) =>
        use.on(path, { javaScriptEnabled: false }, async (page) => {
          assert.equal(await page.locator('section[aria-labelledby="care"] li:visible').count(), 4);
          assert.equal(await page.locator('nav a[aria-current="page"]').count(), 1);
          return (await page.locator('main h2').allTextContents()).join('|');
        }),
      ),
    );
    assert.equal(new Set(orders).size, VIEWS.length);
  });
});

test('the headline shows its status and never says outage', () =>
  use.on(WARD, {}, async (page) => {
    assert.match(await page.locator('h1').innerText(), /^No-water reports in Ward 87 were \d+\.\d times the expected level/);
    assert.equal(await page.locator('.answer .status').innerText(), 'Reported');
    const claims = await page.locator('h1, [data-claim] p').allInnerTexts();
    assert.doesNotMatch(claims.join(' '), /outage/i);
  }));

test('unverified sources are apart from the findings and labelled', () =>
  use.on(WARD, {}, async (page) => {
    const box = page.locator('section.unverified');
    assert.match(await box.innerText(), /Nobody has checked/);
    assert.equal(await box.locator('.status.unverified').count(), sample.candidates.length);
    assert.equal(await page.locator(`section:not(.unverified) a[href="${sample.candidates[0].url}"]`).count(), 0);
  }));

test('a filter is in the address and stays when the view changes', () =>
  use.on(WARD, {}, async (page) => {
    const kinds = () => page.locator('thead th:not([hidden])').count();
    assert.equal(await kinds(), 5);
    await page.getByText('Add a filter').click();
    await page.getByRole('link', { name: 'Only: Leaks' }).click();
    await page.waitForURL('**/ward-87/?kind=network_leak');
    assert.equal(await kinds(), 2);
    await page.getByRole('link', { name: 'Researcher' }).click();
    await page.waitForURL('**/researcher/?kind=network_leak');
    assert.equal(await kinds(), 2);
    assert.equal(await page.locator('section[aria-labelledby="care"] li:visible').count(), 4);
    await page.getByRole('link', { name: /Leaks/ }).click();
    await page.waitForURL('**/ward-87/researcher/');
    assert.equal(await kinds(), 5);
  }));

test('an unknown filter in the address changes nothing', () =>
  use.on(`${WARD}?kind=nonsense`, {}, async (page) => {
    assert.equal(await page.locator('[data-kind][hidden]').count(), 0);
  }));
