// All English text belongs in src/strings/en.ts, so that a translation needs no change to a page.
import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import { test } from 'node:test';

const SRC = new URL('../src/', import.meta.url).pathname;

test('pages and components hold no text of their own', async () => {
  const files = (await readdir(SRC, { recursive: true })).filter((file) => file.endsWith('.astro'));
  const found = [];
  for (const file of files) {
    const source = await readFile(SRC + file, 'utf8');
    const template = source
      .replace(/^---[\s\S]*?\n---/, '')
      .replace(/<(style|script)[\s\S]*?<\/\1>/g, '')
      .replace(/<!--[\s\S]*?-->/g, '');
    for (const [, text] of template.matchAll(/>\s*([^<>{}]*[A-Za-z]{2,}[^<>{}]*)\s*<\//g)) found.push(`${file}: ${text.trim()}`);
    for (const [, text] of template.matchAll(/\s(?:alt|title|placeholder|aria-label|summary)="([^"]+)"/g))
      found.push(`${file}: ${text}`);
  }
  assert.deepEqual(found, []);
});

test('colours are defined once, in tokens.css', async () => {
  const files = (await readdir(SRC, { recursive: true })).filter((f) => /\.(astro|css|ts)$/.test(f));
  const found = [];
  for (const file of files) {
    if (file === 'styles/tokens.css' || file.startsWith('pages/map/')) continue; // a picture has no style sheet
    const source = await readFile(SRC + file, 'utf8');
    const style = file.endsWith('.astro') ? (source.match(/<style[\s\S]*?<\/style>/g) ?? []).join('\n') : source;
    for (const [colour] of style.matchAll(/#[0-9a-f]{3,8}\b(?=\s*[;,)'"])|\brgba?\(/gi)) found.push(`${file}: ${colour}`);
  }
  assert.deepEqual(found, []);
});
