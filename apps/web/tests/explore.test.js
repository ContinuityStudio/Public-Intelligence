// The full map: kind, month and ward, with sample data (PI_WEB_DATA=sample).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const PATH = '/explore/';
const ready = (page) => page.locator('.time').waitFor();
const looks = (page) => page.locator('.wards path').evaluateAll((all) => all.map((el) => el.getAttribute('class')).join());
const now = (page) => page.locator('.when').innerText();
const query = (page) => Object.fromEntries(new URL(page.url()).searchParams);

test('the address opens the same kind, month and ward', () =>
  use.on(`${PATH}?kind=network_leak&month=2025-06&ward=87`, {}, async (page) => {
    await ready(page);
    assert.equal(await now(page), 'June 2025');
    assert.equal(await page.locator('input[name="kind"]:checked').inputValue(), 'network_leak');
    assert.equal(await page.locator('.card .name').innerText(), 'Ward 87');
    assert.match(await page.locator('.card .figure').innerText(), /^\d\.\dx/);
    assert.equal(await page.locator('.card .answer .button').getAttribute('href'), '/water/ward-87/?kind=network_leak');
    assert.deepEqual(query(page), { kind: 'network_leak', month: '2025-06', ward: '87' });
  }));

test('a wrong address falls back to the latest settled month', () =>
  use.on(`${PATH}?kind=x&month=1999-01&ward=999`, {}, async (page) => {
    await ready(page);
    assert.equal(await now(page), 'June 2026');
    assert.equal(await page.locator('.card .empty').isVisible(), true);
    assert.deepEqual(query(page), { kind: 'supply_failure', month: '2026-06' });
  }));

test('the slider moves with the arrow keys, and provisional months are marked on slider and map', () =>
  use.on(PATH, {}, async (page) => {
    await ready(page);
    const before = await looks(page);
    await page.locator('#month').focus();
    await page.keyboard.press('ArrowLeft');
    assert.equal(await now(page), 'May 2026');
    assert.notEqual(await looks(page), before);
    await page.keyboard.press('End');
    assert.equal(await now(page), 'September 2026');
    assert.match(await page.locator('.note').innerText(), /Provisional/);
    assert.match(await page.locator('#month').getAttribute('aria-valuetext'), /September 2026\. Provisional/);
    assert.equal(await page.locator('.bars .provisional').count(), 3);
    const marks = new Set((await looks(page)).split(','));
    assert.ok(marks.has('provisional') && !marks.has('above') && !marks.has('above-strong') && !marks.has('below'));
    assert.equal(query(page).month, '2026-09');
  }));

test('the colour of a figure is the same in every month', () =>
  use.on(PATH, {}, async (page) => {
    await ready(page);
    await page.locator('.controls [data-table]').click();
    const seen = new Map();
    await page.locator('#month').focus();
    await page.keyboard.press('Home');
    for (let i = 0; i < 12; i += 1) {
      const pairs = await page.evaluate(() =>
        [...document.querySelectorAll('.wards a')].map((a) => {
          const cells = document.querySelectorAll(`[data-row="${a.dataset.code}"] td`);
          return [`${cells[1].textContent}|${cells[2].textContent}`, a.querySelector('path').getAttribute('class')];
        }),
      );
      for (const [figure, look] of pairs) {
        // 0.5 and 1.5 are rounded in the table, so both strengths can stand beside them.
        if (/^(0\.5|1\.5)\|/.test(figure)) continue;
        assert.equal(seen.get(figure) ?? look, look, figure);
        seen.set(figure, look);
      }
      await page.keyboard.press('ArrowRight');
    }
    assert.ok(seen.size > 10);
  }));

test('play starts only when it is pressed, by keyboard too, and can be paused', () =>
  use.on(PATH, {}, async (page) => {
    await page.clock.install();
    await page.goto(page.url());
    await ready(page);
    await page.clock.runFor(5000);
    assert.equal(await now(page), 'June 2026');
    await page.locator('#play').focus();
    await page.keyboard.press('Enter');
    await page.clock.runFor(1000);
    assert.equal(await now(page), 'July 2026');
    assert.equal(await page.locator('#play').innerText(), 'Pause');
    await page.keyboard.press('Space');
    await page.clock.runFor(5000);
    assert.equal(await now(page), 'July 2026');
  }));

test('with reduced motion the button moves one month at a time', () =>
  use.on(PATH, { reducedMotion: 'reduce' }, async (page) => {
    await page.clock.install();
    await page.goto(page.url());
    await ready(page);
    assert.equal(await page.locator('#play').innerText(), 'Next month');
    await page.locator('#play').click();
    await page.clock.runFor(5000);
    assert.equal(await now(page), 'July 2026');
  }));

test('the table follows the choice, and a ward outside the frame opens the whole city', () =>
  use.on(PATH, {}, async (page) => {
    await ready(page);
    const near = await page.locator('.map').getAttribute('viewBox');
    await page.getByText('Leaks', { exact: true }).click();
    await page.waitForURL('**kind=network_leak**');
    assert.match(await page.locator('caption').textContent(), /^Leaks, June 2026$/);
    await page.locator('.controls [data-table]').click();
    assert.equal(await page.locator('tbody tr:visible').count(), 118);
    assert.match(await page.locator('[data-row="087"] a').getAttribute('href'), /\/water\/ward-87\/\?kind=network_leak$/);
    await page.locator('.view').click();
    assert.notEqual(await page.locator('.map').getAttribute('viewBox'), near);
    await page.locator('.wards a[data-code="087"]').click();
    assert.equal(query(page).ward, '87');
  }));

test('hidden counts stay hidden in the figures that are sent to the reader', () =>
  use.on(PATH, {}, async (page) => {
    const file = await page.evaluate(() => fetch('/explore/supply_failure.json').then((r) => r.json()));
    const [marks, reports, ratios] = file.wards['017'];
    assert.ok(marks.includes('h'));
    [...marks].forEach((mark, i) => mark === 'h' && assert.deepEqual([reports[i], ratios[i]], [null, null]));
  }));

test('without JavaScript the page shows the latest settled month and all caveats', () =>
  use.on(PATH, { javaScriptEnabled: false }, async (page) => {
    assert.match(await page.locator('main').innerText(), /latest settled month/);
    assert.equal(await page.locator('section[aria-labelledby="care"] li:visible').count(), 4);
    await page.locator('details summary').click();
    assert.equal(await page.locator('tbody tr').count(), 118);
  }));
