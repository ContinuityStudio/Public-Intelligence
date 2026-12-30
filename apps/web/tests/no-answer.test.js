// The screens for when there is no answer. Each case starts from its sample file (PI_WEB_DATA=sample).
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const sample = async (name) => JSON.parse(await readFile(new URL(`../fixtures/${name}.json`, import.meta.url), 'utf8')).data;
const plain = async (at) => (await at.innerText()).replace(/\s+/g, ' ').trim();

/** Types the search of a sample file, without JavaScript, and checks the page that opens. */
const search = (name, path, check) => async () => {
  const data = await sample(name);
  await use.on('/', { javaScriptEnabled: false }, async (page) => {
    await page.locator('main input[name="q"]').first().fill(data.query.text);
    await page.locator('main form[role="search"] button').first().click();
    assert.equal(new URL(page.url()).pathname, path);
    assert.ok(!page.url().includes(encodeURIComponent(data.query.text)));
    assert.equal(await page.locator('main :is(a[href], button)').count() > 0, true, 'there is a next step');
    await check(page, data);
  });
};

test('a topic that is not covered: what is missing, what is closest, unverified sources and requests',
  search('search-not-covered', '/ask/municipal-spending/ward-87/', async (page, data) => {
    const main = await plain(page.locator('main'));
    assert.ok(main.includes(data.not_covered_yet.reason));
    assert.ok(await page.locator('main a[href^="/water/ward-87/"]').count() > 0, 'the closest covered topic');
    assert.match(await plain(page.locator('[aria-labelledby="others"]')), /Municipal spending 3 people asked/);
    const found = page.locator('section.unverified');
    assert.equal(await found.locator('li').count(), data.candidates.length);
    assert.match(await plain(found), /Not verified Sample publisher/);
    // Water has figures. The other rows are dashed, so a gap is never drawn as a zero.
    const rows = await page.locator('.known li').evaluateAll((all) => all.map((li) => [li.innerText, li.querySelectorAll('.none').length, li.querySelectorAll('i').length]));
    for (const [text, none, cells] of rows) assert.equal(none, text.includes('Water') ? 0 : cells, text);
  }));

test('a place outside Cape Town: says so, and offers a search, a request and an example',
  search('search-outside', '/outside/', async (page) => {
    assert.match(await plain(page.locator('h1')), /only cover Cape Town/);
    assert.equal(await page.locator('main form[role="search"]').count(), 1);
    assert.equal(await page.locator('main form[method="post"] select[name="topic_id"] option').count(), 2);
    assert.equal(await page.locator('main a[href^="/water/ward-"]').count(), 1);
  }));

test('a search that we did not understand: pick a topic and a place',
  search('search-not-understood', '/not-understood/', async (page) => {
    await page.locator('.pick input[name="place"]').fill('Ward 87');
    await page.locator('.pick button').click();
    assert.equal(new URL(page.url()).pathname, '/water/ward-87/');
  }));

test('an unverified source says where it stands, and is never a finding', () =>
  use.on('/water/ward-87/', {}, async (page) => {
    await page.locator('section.unverified a[href^="/unverified/"]').click();
    const main = await plain(page.locator('main'));
    assert.match(main, /Not verified Sample publisher.*Do not treat it as one of our findings/);
    assert.match(await plain(page.locator('[aria-current="step"]')), /Waiting for a person/);
    await page.getByRole('link', { name: 'Back to the page' }).click();
    assert.equal(new URL(page.url()).pathname, '/water/ward-87/');
  }));

test('no request form asks for contact details', async () => {
  for (const path of ['/ask/municipal-spending/', '/ask/municipal-spending/ward-87/', '/outside/']) {
    const names = await use.on(path, {}, (page) => page.locator('form[method="post"] [name]').evaluateAll((all) => all.map((x) => x.name)));
    assert.deepEqual(names, ['topic_id', 'place'], path);
  }
});

test('when search is down, every ward and topic can still be opened', () =>
  use.on('/search-down/', { javaScriptEnabled: false }, async (page) => {
    const { features } = await sample('wards');
    assert.equal(await page.locator('.wards a').count(), features.length);
    assert.ok(await page.locator('main a[href="/ask/municipal-spending/"]').count());
  }));
