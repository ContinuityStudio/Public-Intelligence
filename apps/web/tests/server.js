// Serves dist/ the way a web host does, with gzip, and counts the bytes it sends for each visit.
import { readFile, readdir } from 'node:fs/promises';
import { createServer } from 'node:http';
import { extname, join, normalize } from 'node:path';
import { gzipSync } from 'node:zlib';

const DIST = new URL(`../${process.env.PI_WEB_DIST ?? 'dist'}/`, import.meta.url).pathname;
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.csv': 'text/csv; charset=utf-8',
  '.woff2': 'font/woff2',
};

/** Where the real API sends a search, for the searches in the sample files. */
async function pageFor(query) {
  for (const [name, page] of Object.entries({
    'search-not-covered': '/ask/municipal-spending/ward-87/',
    'search-outside': '/outside/',
    'search-not-understood': '/not-understood/',
  })) {
    const { data } = JSON.parse(await readFile(new URL(`../fixtures/${name}.json`, import.meta.url), 'utf8'));
    if (query.get('q') === data.query.text) return page;
  }
  return '/water/ward-87/';
}

/** Answers like the real API, from the sample files. */
async function api(url, response) {
  const path = url.pathname.slice('/api'.length);
  if (path === '/suggestions') {
    const { data } = JSON.parse(await readFile(new URL('../fixtures/suggestions.json', import.meta.url), 'utf8'));
    const typed = url.searchParams.get('q');
    const empty = { places: [], topics: [] };
    response.writeHead(200, { 'content-type': 'application/json' });
    response.end(JSON.stringify(typed.startsWith('zz') ? empty : data));
  } else if (path === '/find') response.writeHead(303, { location: await pageFor(url.searchParams) }).end();
  else if (path === '/ask') response.writeHead(303, { location: '/ask/thanks/' }).end();
  else if (path === '/report') response.writeHead(303, { location: '/report/thanks/' }).end();
  else response.writeHead(404).end();
}

/** The address of every page in the build. */
export async function pagePaths() {
  const files = await readdir(DIST, { recursive: true });
  return files
    .filter((file) => file.endsWith('.html'))
    .map((file) => `/${file.replace(/index\.html$/, '')}`)
    .sort();
}

export async function serve() {
  const sent = new Map();
  const server = createServer(async (request, response) => {
    const url = new URL(request.url, 'http://localhost');
    if (url.pathname.startsWith('/api/')) return api(url, response);
    const path = normalize(decodeURIComponent(new URL(request.url, 'http://localhost').pathname));
    const file = join(DIST, path.endsWith('/') ? `${path}index.html` : path);
    try {
      let body = await readFile(file);
      const headers = { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream' };
      if (extname(file) !== '.woff2') {
        body = gzipSync(body);
        headers['content-encoding'] = 'gzip';
      }
      const visit = request.headers['x-visit'];
      sent.set(visit, (sent.get(visit) ?? 0) + body.length);
      response.writeHead(200, headers).end(body);
    } catch {
      response.writeHead(404).end();
    }
  });
  await new Promise((ready) => server.listen(0, '127.0.0.1', ready));
  return { url: `http://127.0.0.1:${server.address().port}`, sent: (visit) => sent.get(visit) ?? 0, close: () => server.close() };
}
