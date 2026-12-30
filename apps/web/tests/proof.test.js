// How a reader checks a finding, with sample data (PI_WEB_DATA=sample).
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const WARD = '/water/ward-87/';
const FIGURE = `${WARD}proof/supply-failure/`;
const text = async (at) => (await at.innerText()).replace(/\s+/g, ' ').trim();
const get = (path) => fetch(use.site.url + path);

test('every finding on every screen links to its proof', async () => {
  const pages = {
    '/': '[aria-labelledby="now"] li:has(a[href="/water/ward-87/"]) .how',
    [WARD]: '.state a',
    [`${WARD}journalist/`]: '[data-claim] a[data-proof]',
    '/explore/?ward=87': '.card .how',
  };
  for (const [path, place] of Object.entries(pages)) {
    const all = await use.on(path, {}, async (page) => {
      await page.locator(place).first().waitFor();
      return page.locator(place).evaluateAll((links) => links.map((a) => a.getAttribute('href')));
    });
    for (const href of all) assert.match(await (await get(href)).text(), /class="proof"/, `${path} to ${href}`);
  }
  await use.on(WARD, {}, async (page) => {
    assert.equal(await page.locator('[data-claim]').count(), await page.locator('[data-claim] a[data-proof]').count());
    assert.equal(await page.locator('.checks > li').count(), await page.locator('.checks a[data-proof]').count());
  });
});

test('status, confidence and review stand together, each with its meaning', () =>
  use.on('/proof/1/', {}, async (page) => {
    const states = await page.locator('.states > div').evaluateAll((all) => all.map((el) => [...el.children].map((x) => x.textContent.trim())));
    assert.deepEqual(states.map(([label]) => label), ['Reported', 'Medium confidence', 'Checked by a person']);
    assert.ok(states.every(([, means]) => means.length > 20));
  }));

test('the steps say how many records went at each step, and missing records are listed', () =>
  use.on('/proof/1/', { javaScriptEnabled: false }, async (page) => {
    const steps = await page.locator('.steps li').allInnerTexts();
    assert.equal(steps.length, 5);
    assert.match(steps[1].replace(/\s+/g, ' '), /Duplicates removed 453 900 28 410 fewer/);
    assert.match(await text(page.locator('.parts .gap')), /^Missing Last three months/);
  }));

test('an earlier version can be read, and its old address says what replaced it', async () => {
  await use.on('/proof/1/', {}, async (page) => {
    await page.getByText('Version history').click();
    assert.match(await text(page.locator('.versions')), /1\.82 times.*Why it changed: The City added late records\..*1\.75 times/);
  });
  await use.on('/proof/0/', {}, async (page) => {
    assert.match(await text(page.locator('main')), /corrected.*1\.75 times/);
    assert.equal(await page.locator('main a[href="/proof/1/"]').count(), 1);
  });
});

test('the download holds the same rows, with source, dates and licence', async () => {
  const lines = (await (await get(`${FIGURE.slice(0, -1)}.csv`)).text()).trim().split('\r\n');
  const names = lines[0].split(',');
  for (const name of ['month', 'reports', 'sources', 'licences', 'period_start', 'period_end', 'fetched', 'status', 'read_with_care']) assert.ok(names.includes(name), name);
  assert.ok(lines.slice(1).every((line) => line.includes('Sample source') && line.includes('City of Cape Town: sample')));
  await use.on(FIGURE, {}, async (page) => {
    assert.equal(await page.locator('.proof tbody tr').count(), lines.length - 1);
    assert.equal(await page.locator('.download').getAttribute('href'), `${FIGURE.slice(0, -1)}.csv`);
  });
});

test('the panel opens beside the page, closes with Escape, and gives the focus back', () =>
  use.on(WARD, {}, async (page) => {
    const link = page.locator('.state a[data-proof]');
    await link.focus();
    await page.keyboard.press('Enter');
    await page.locator('.proof-panel .proof').waitFor();
    assert.equal(page.url(), use.site.url + WARD);
    assert.equal(await text(page.locator('.proof-panel h2').first()), 'How we know');
    const axe = await readFile(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8');
    await page.evaluate(axe);
    assert.deepEqual(await page.evaluate(async () => (await globalThis.axe.run('.proof-panel')).violations.map((v) => v.id)), []);
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('.proof-panel').isVisible(), false);
    assert.equal(await link.evaluate((el) => el === document.activeElement), true);
  }));

test('without JavaScript, or when the panel cannot load, the link opens the page', async () => {
  await use.on(WARD, { javaScriptEnabled: false }, async (page) => {
    await page.locator('.state a').first().click();
    await page.waitForURL(`**${FIGURE}`);
  });
  await use.on(WARD, {}, async (page) => {
    await page.evaluate(() => (globalThis.fetch = () => Promise.reject(new Error('offline'))));
    await page.locator('.state a[data-proof]').click();
    await page.waitForURL(`**${FIGURE}`);
  });
});

test('a mistake report names the finding, and asks for no name or contact details', async () => {
  const fields = (page, at) => page.locator(`${at} [name]`).evaluateAll((all) => all.map((el) => [el.name, el.type]));
  await use.on('/proof/1/', {}, async (page) => {
    assert.deepEqual(await fields(page, '.proof form'), [['about', 'hidden'], ['ref', 'hidden'], ['message', 'textarea']]);
    assert.equal(await page.locator('.proof [name="ref"]').inputValue(), '1');
    assert.match(await page.locator('.proof form').textContent(), /Do not type names, phone numbers or addresses/);
  });
  await use.on('/report/', {}, async (page) => {
    assert.deepEqual(await fields(page, 'main form'), [['about', 'hidden'], ['message', 'textarea']]);
    await page.locator('main textarea').fill('The figure for this ward looks wrong to me.');
    await Promise.all([page.waitForURL('**/report/thanks/'), page.locator('main button').click()]);
  });
});
