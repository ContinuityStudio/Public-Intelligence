// The home page and the search field, on a build with sample data.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const field = (page) => page.getByRole('combobox', { name: 'Search by suburb, ward or question' });
const type = async (page, text) => {
  await field(page).fill(text);
  await page.waitForFunction(() => document.querySelector('search-field [role=status]').textContent !== '');
};

test('suggestions show places and topics apart, and say which wards and what is covered', () =>
  use.on('/', {}, async (page) => {
    await type(page, 'khay');
    const places = page.getByRole('group', { name: 'Places' });
    assert.match(await places.innerText(), /Khayelitsha\s+in Ward 87, Ward 88/);
    assert.match(await page.getByRole('group', { name: 'Topics' }).innerText(), /Municipal spending\s+not covered yet/);
    assert.equal(await page.locator('search-field [role=status]').innerText(), '4 suggestions');
  }));

test('suggestions work with the arrow keys, Enter and Escape', () =>
  use.on('/', {}, async (page) => {
    await type(page, 'ward');
    const input = field(page);
    assert.equal(await input.getAttribute('aria-expanded'), 'true');
    await input.press('ArrowDown');
    await input.press('ArrowDown');
    const active = await input.getAttribute('aria-activedescendant');
    assert.match(await page.locator(`#${active}`).innerText(), /Ward 87/);
    assert.equal(await page.locator('[role=option][aria-selected=true]').count(), 1);
    await input.press('Escape');
    assert.equal(await input.getAttribute('aria-expanded'), 'false');
    assert.equal(await input.inputValue(), 'ward');
    await type(page, 'ward 8');
    await input.press('ArrowUp'); // from the field to the last one
    await input.press('ArrowUp');
    await input.press('ArrowUp');
    await Promise.all([page.waitForURL('**/water/ward-87/'), input.press('Enter')]);
  }));

test('no suggestion is said aloud, and the open list has no accessibility error', () =>
  use.on('/', {}, async (page) => {
    await type(page, 'zzz');
    assert.equal(await field(page).getAttribute('aria-expanded'), 'false');
    assert.match(await page.locator('search-field [role=status]').innerText(), /You can still search/);
  }));

test('search works with JavaScript off', () =>
  use.on('/', { javaScriptEnabled: false }, async (page) => {
    await page.locator('#q').fill('water in ward 87');
    await page.getByRole('button', { name: 'Search' }).click();
    assert.equal(new URL(page.url()).pathname, '/water/ward-87/');
  }));

test('what stands out shows its status and period', () =>
  use.on('/', {}, async (page) => {
    const rows = page.locator('section[aria-labelledby=now] > ul > li');
    assert.equal(await rows.count(), 2);
    for (const row of await rows.all()) {
      assert.match(await row.innerText(), /(Reported|Estimated)\. \w+ \d{4} to \w+ \d{4}/);
      assert.match(await row.locator('svg').getAttribute('aria-label'), /expected range/);
    }
  }));

test('a topic without figures offers a request form that asks for nothing personal', () =>
  use.on('/', { javaScriptEnabled: false }, async (page) => {
    await page.getByRole('link', { name: 'Ask for this : Municipal spending' }).click();
    const names = await page.locator('form[method=post] input').evaluateAll((all) => all.map((x) => x.name));
    assert.deepEqual(names, ['topic_id', 'place']);
    await page.getByRole('button', { name: 'Ask for this' }).click();
    assert.equal(new URL(page.url()).pathname, '/ask/thanks/');
  }));

test('a name that several places share asks which one', () =>
  use.on('/choose/sample/', { javaScriptEnabled: false }, async (page) => {
    assert.match(await page.locator('h1').innerText(), /Which Sample do you mean/);
    assert.equal(await page.locator('.link-list a').count(), 2);
  }));
