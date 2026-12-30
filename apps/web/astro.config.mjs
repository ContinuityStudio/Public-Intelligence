import { defineConfig } from 'astro/config';

// Every page is built ahead of time. There is no web server code here: search, corrections and
// coverage requests go to the API in serving/api.
export default defineConfig({
  output: 'static',
  site: process.env.PI_SITE_URL ?? 'http://localhost:4321',
  trailingSlash: 'always',
  build: { format: 'directory' },
  devToolbar: { enabled: false },
});
