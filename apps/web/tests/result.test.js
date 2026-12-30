// The result page: the same facts in every reading view, and the choices in the page address.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { describe, test } from 'node:test';
import { useSite } from './browser.js';

const use = useSite();
const WARD = '/water/ward-87/';
const VIEWS = [WARD, `${WARD}journalist/`, `${WARD}councillor/`, `${WARD}researcher/`];
const { data: near } = JSON.parse(await readFile(new URL('../fixtures/events.json', import.meta.url), 'utf8'));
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
    const kinds = () => page.locator('section[aria-labelledby="trend"] thead th:not([hidden])').count();
    assert.equal(await kinds(), 9);
    await page.getByText('Add a filter').click();
    await page.getByRole('link', { name: 'Only: Leaks' }).click();
    await page.waitForURL('**/ward-87/?kind=network_leak');
    assert.equal(await kinds(), 3);
    await page.getByRole('link', { name: 'Researcher' }).click();
    await page.waitForURL('**/researcher/?kind=network_leak');
    assert.equal(await kinds(), 3);
    assert.equal(await page.locator('section[aria-labelledby="care"] li:visible').count(), 4);
    await page.getByRole('link', { name: /Leaks/ }).click();
    await page.waitForURL('**/ward-87/researcher/');
    assert.equal(await kinds(), 9);
  }));

test('an unknown filter in the address changes nothing', () =>
  use.on(`${WARD}?kind=nonsense`, {}, async (page) => {
    assert.equal(await page.locator('[data-kind][hidden]').count(), 0);
  }));

test('a filter shows the chart of that kind alone', () =>
  use.on(`${WARD}?kind=network_leak`, {}, async (page) => {
    const charts = page.locator('section[aria-labelledby="trend"] [data-kinds]:visible');
    assert.equal(await charts.count(), 1);
    assert.deepEqual(await charts.locator('li').allInnerTexts(), ['Leaks']);
  }));

test('the charts say in words what they show, and hidden months are never a zero', () =>
  use.on(WARD, { javaScriptEnabled: false }, async (page) => {
    const labels = await page.locator('main svg[role="img"]:visible').evaluateAll((all) => all.map((el) => el.getAttribute('aria-label')));
    assert.ok(labels.length >= 2 && labels.every((label) => label.length > 40));
    assert.match(labels.join(' '), /Ward 87: 1\.8x expected, likely between/);
    assert.match(await page.locator('main').innerText(), /Provisional/);
    const cells = await page.locator('main td').allTextContents();
    assert.ok(cells.includes('Hidden') && cells.includes('No figure'));
  }));

test('every view prints on one A4 page, with every caveat', async () => {
  for (const path of VIEWS) {
    await use.on(path, {}, async (page) => {
      const pdf = await page.pdf({ preferCSSPageSize: true });
      assert.equal(pdf.toString('latin1').match(/\/Type\s*\/Page\b/g).length, 1, path);
      await page.emulateMedia({ media: 'print' });
      assert.equal(await page.locator('section[aria-labelledby="care"] li:visible').count(), 4);
      assert.ok(await page.locator('.answer .status').isVisible());
    });
  }
});

test('small areas hide low counts, and the map is too coarse for an address', () =>
  use.on(WARD, {}, async (page) => {
    const { data: area } = JSON.parse(await readFile(new URL('../fixtures/area.json', import.meta.url), 'utf8'));
    const map = page.locator('section[aria-labelledby="cluster-supply_failure"]');
    const hidden = area.cells.filter((c) => c.reports.state === 'hidden').length;
    assert.ok(hidden > 0);
    assert.deepEqual([...new Set(await map.locator('svg .unknown title').allTextContents())], ['Hidden']);
    assert.equal(await map.locator('svg .unknown').count(), hidden);
    assert.equal((await map.locator('td').allTextContents()).filter((text) => text === 'Hidden').length, hidden);
    // The frame is 400 wide. One kilometre is at most 80 of them, so the map never shows less than 5 km.
    const kilometre = Number((await map.locator('.scale').getAttribute('d')).split('h')[1]);
    assert.ok(kilometre > 0 && kilometre <= 80);
    assert.match(await map.innerText(), /Settled months only/);
  }));

test('kinds of report stay apart, with provisional months marked', () =>
  use.on(WARD, {}, async (page) => {
    const chart = page.locator('section[aria-labelledby="kinds"]');
    assert.equal(await chart.locator('svg[role="img"] g[data-kind]').count(), 4);
    assert.ok((await chart.locator('svg[role="img"] rect.provisional').count()) >= 9);
    assert.match(await chart.locator('svg[role="img"]').innerHTML(), /Provisional/);
    assert.equal(await chart.locator('thead th').count(), 5);
    assert.doesNotMatch(await chart.innerText(), /total|score/i);
  }));

test('choosing the kind that already leads keeps its charts', () =>
  use.on(`${WARD}?kind=supply_failure`, {}, async (page) => {
    for (const id of ['trend', 'cluster-supply_failure', 'against-supply_failure', 'kinds'])
      assert.ok(await page.locator(`section[aria-labelledby="${id}"]`).isVisible(), id);
    assert.equal(await page.locator('section[aria-labelledby="trend"] svg:visible').count(), 1);
  }));

test('each explanation has a question, a finding, a verdict and a method, and none states a cause', () =>
  use.on(WARD, { javaScriptEnabled: false }, async (page) => {
    const { data: sampled } = JSON.parse(await readFile(new URL('../fixtures/explanations.json', import.meta.url), 'utf8'));
    const part = page.locator('section[aria-labelledby="explain"]');
    const rows = part.locator('.checks > li');
    assert.equal(await rows.count(), sampled.checks.length);
    for (const [i, check] of sampled.checks.entries()) {
      const row = rows.nth(i);
      assert.equal(await row.locator('h3').innerText(), check.question);
      assert.equal(await row.locator('.verdict').innerText(), check.verdict_label);
      assert.equal(await row.getByRole('link', { name: 'How we know' }).count(), 1);
      assert.equal(await row.locator('svg[role="img"]').count(), check.line.length ? 1 : 0);
    }
    // Every verdict is drawn the same way. Only a missing record has a dashed line.
    const looks = await rows.locator('.verdict .status').evaluateAll((all) => all.map((el) => {
      const { color, fontWeight, fontSize, borderTopWidth } = getComputedStyle(el);
      return [color, fontWeight, fontSize, borderTopWidth].join();
    }));
    assert.equal(new Set(looks).size, 1);
    assert.equal(await part.locator('[data-verdict="missing"] .status.unverified').count(), 1);
    const text = await page.locator('main').innerText();
    assert.match(text, /They do not find a cause/);
    assert.doesNotMatch(text, /because of|caused by|due to|the cause is|led to|resulted in/i);
    assert.doesNotMatch(text, /follow this question/i);
  }));

test('a request for a missing record can be edited, and nothing that is typed leaves the page', () =>
  use.on(WARD, {}, async (page) => {
    const part = page.locator('section[aria-labelledby="explain"] .missing');
    await part.locator('summary').click();
    const box = part.getByLabel('Your request');
    assert.match(await box.inputValue(), /Ward 87, for the period January 2026 to June 2026/);
    assert.match(await part.innerText(), /We do not send it/);
    assert.equal(await part.locator('.unverified').count(), 1);
    assert.equal(await part.locator('form, button').count(), 0);
    const sent = [];
    page.on('request', (r) => sent.push(r.url()));
    await box.fill('My own words');
    await box.blur();
    await page.waitForTimeout(200);
    assert.deepEqual(sent, []);
    assert.equal(await box.evaluate((el) => el.form), null);
  }));

test('announced City work is dated and linked, apart from what nobody has checked, and never called a cause', () =>
  use.on(WARD, {}, async (page) => {
    const part = page.locator('section[aria-labelledby="timeline"]');
    const work = part.locator('.work li');
    assert.equal(await work.count(), near.events.length);
    assert.equal(await work.first().evaluate((el) => getComputedStyle(el).borderTopStyle), 'solid');
    await part.locator('summary').click();
    const list = part.locator('.list li');
    assert.equal(await list.count(), near.events.length + near.candidates.length);
    for (const [i, event] of [...near.events, ...near.candidates].entries()) {
      assert.equal(await list.nth(i).locator('a').getAttribute('href'), event.url);
      assert.equal(await list.nth(i).locator('.unverified').count(), i < near.events.length ? 0 : 1);
    }
    const text = await part.innerText();
    assert.ok(text.includes(near.note) && text.includes(near.limitations[0]));
    assert.doesNotMatch(text, /because of|caused by|due to|led to|resulted in/i);
  }));

test('the timeline marks what is unverified or missing with a dashed line', () =>
  use.on(WARD, {}, async (page) => {
    const part = page.locator('section[aria-labelledby="timeline"]');
    assert.match(await part.innerText(), /close in time are not necessarily related/);
    const dots = part.locator('.line ul:not(.work) li');
    assert.equal(await dots.count(), sample.candidates.length + near.candidates.length);
    assert.equal(await dots.first().evaluate((el) => getComputedStyle(el).borderTopStyle), 'dashed');
    assert.match(await dots.first().innerText(), /Not verified/);
    assert.ok((await part.locator('rect.provisional').count()) > 0);
    assert.notEqual(await part.locator('rect.none').first().evaluate((el) => getComputedStyle(el).strokeDasharray), 'none');
  }));
