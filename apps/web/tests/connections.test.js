// What a ward's findings are linked to, with sample data (PI_WEB_DATA=sample).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const PATH = '/water/ward-87/connections/';
const words = async (at) => (await at.innerText()).replace(/\s+/g, ' ').trim();

test('a chosen line shows its proof, source and date, the same as the list does', () =>
  use.on(PATH, {}, async (page) => {
    const count = await page.locator('.list li[id]').count();
    assert.equal(await page.locator('[data-line]').count(), count);
    assert.equal(await page.locator('.panel option').count(), count);
    for (let n = 1; n <= count; n += 1) {
      await page.locator('.panel select').selectOption(String(n));
      assert.equal(await page.locator('.chosen').getAttribute('data-line'), String(n));
      const shown = await words(page.locator('.panel .shown'));
      for (const part of ['Why they are joined', 'Sample source', '5 October 2026', 'What it does not show']) assert.ok(shown.includes(part), part);
      assert.ok(page.url().endsWith(`#link-${n}`));
    }
    const panel = await words(page.locator('.panel .shown'));
    await page.locator('.list > summary').click();
    assert.equal(await words(page.locator(`#link-${count} article`)), panel);
  }));

test('a click on a line chooses it, and an address opens its link', () =>
  use.on(`${PATH}#link-2`, {}, async (page) => {
    assert.equal(await page.locator('.chosen').getAttribute('data-line'), '2');
    await page.locator('[data-line="3"] .hit').dispatchEvent('click');
    assert.equal(await page.locator('.panel select').inputValue(), '3');
  }));

test('a box that is missing or not verified is dashed', () =>
  use.on(PATH, {}, async (page) => {
    const styles = await page.locator('.box').evaluateAll((all) => all.map((el) => [el.innerText.replace(/\s+/g, ' '), getComputedStyle(el).borderTopStyle]));
    const dashed = styles.filter(([, style]) => style === 'dashed').map(([text]) => text);
    assert.equal(dashed.length, 2);
    assert.ok(dashed.some((text) => text.startsWith('Completion record')) && dashed.some((text) => text.endsWith('Not verified')));
  }));

test('"This link is wrong" sends a report that already names the link', () =>
  use.on(PATH, {}, async (page) => {
    await page.locator('.panel select').selectOption('2');
    await page.locator('.panel summary').click();
    const form = page.locator('.panel form');
    assert.equal(await form.locator('[name="about"]').inputValue(), 'link');
    assert.match(await form.locator('[name="ref"]').inputValue(), /\|REPORTS_ON\|/);
    assert.deepEqual(await form.locator('[name]').evaluateAll((all) => all.map((el) => el.name)), ['about', 'ref', 'message']);
    await form.locator('textarea').fill('The ward number in this record is wrong.');
    await Promise.all([page.waitForURL('**/report/thanks/'), form.locator('button').click()]);
  }));

test('without JavaScript the list is open and has every link, missing record and report form', () =>
  use.on(PATH, { javaScriptEnabled: false }, async (page) => {
    const count = await page.locator('[data-line]').count();
    assert.ok(count > 0);
    assert.equal(await page.locator('.list article:visible').count(), count);
    assert.equal(await page.locator('.missing').isVisible(), true);
    assert.equal(await page.locator('.panel').isVisible(), false);
    await page.locator('.list article summary').first().click();
    assert.equal(await page.locator('.list article form').first().isVisible(), true);
  }));
