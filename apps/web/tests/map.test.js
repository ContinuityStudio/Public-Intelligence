// The ward map on a build with sample data (PI_WEB_DATA=sample).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const PATH = '/';

test('the map draws 118 wards, with a legend, a scale and a source line', () =>
  use.on(PATH, {}, async (page) => {
    assert.equal(await page.locator('ward-map .wards path').count(), 118);
    for (const part of ['.legend', '.scale', 'figcaption']) assert.ok(await page.locator(`ward-map ${part}`).isVisible(), part);
  }));

test('hidden, missing and low values differ by more than colour', () =>
  use.on(PATH, {}, async (page) => {
    const fill = (kind) => page.locator(`.wards path.${kind}`).first().evaluate((el) => getComputedStyle(el).fill);
    assert.match(await fill('hidden'), /map-hidden/);
    assert.match(await fill('missing'), /map-missing/);
    assert.match(await fill('below'), /^rgb/);
    const keys = await page.locator('.legend li').allInnerTexts();
    assert.equal(keys.length, 2); // hidden and missing: the sample month is settled
  }));

for (const [way, options, act] of [
  ['mouse', {}, (page) => page.locator('[data-code="087"] path').click()],
  ['touch', { hasTouch: true }, (page) => page.locator('[data-code="087"] path').tap()],
  ['keyboard', {}, async (page) => {
    await page.locator('#map-ward').focus();
    await page.keyboard.type('Ward 87');
  }],
]) {
  test(`a ward can be selected by ${way}`, () =>
    use.on(PATH, options, async (page) => {
      await page.locator('#map-ward').selectOption('');
      assert.equal(await page.locator('.picked').isVisible(), false);
      await act(page);
      const text = await page.locator('.picked').innerText();
      assert.match(text, /Ward 87/);
      assert.match(text, /1\.8x expected/);
      assert.equal(await page.locator('.picked a').getAttribute('href'), '/water/ward-87/');
    }));
}

test('without JavaScript a ward is a link and the table has every value', () =>
  use.on(PATH, { javaScriptEnabled: false }, async (page) => {
    assert.equal(await page.locator('[data-code="087"]').getAttribute('href'), '/water/ward-87/');
    await page.locator('ward-map summary').click();
    const rows = await page.locator('ward-map tbody tr').allInnerTexts();
    assert.equal(rows.length, 118);
    assert.match(rows[86], /Ward 87\s+36\s+20\s+1\.8\s+above the expected range/);
    assert.match(rows[16], /Ward 17\s+Hidden\s+6\s+Hidden\s+fewer than 5 reports/);
    assert.match(rows[22], /No figure/);
  }));
