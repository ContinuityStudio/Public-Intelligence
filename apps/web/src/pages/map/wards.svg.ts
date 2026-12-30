/** All wards in one grey picture, shared by the small maps on other pages. */
import type { APIRoute } from 'astro';
import * as data from '../../lib/data';
import { SMALL, smallShapes } from '../../lib/map';

export const GET: APIRoute = () => {
  const wards = data.wards();
  const d = wards ? smallShapes(wards).map((s) => s.d).join('') : '';
  const { width, height } = SMALL.size;
  return new Response(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">` +
      `<path d="${d}" fill="${'#e6e6e2'}" stroke="${'#ffffff'}" stroke-width="0.8"/></svg>`,
    { headers: { 'Content-Type': 'image/svg+xml' } },
  );
};
